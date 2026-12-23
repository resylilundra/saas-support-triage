from src.rag.chunk import chunk_by_heading, chunk_fixed_size
from src.rag.embed import FakeEmbedder, LocalMultilingualEmbedder, OpenAIEmbedder
from src.rag.retrieve import Retriever
from src.rag.store import QdrantVectorStore


def article(article_id="kb-example-en", language="en", body=None):
    return {
        "id": article_id,
        "language": language,
        "topic_id": "example",
        "title": "Example help article",
        "body": body or "abcdefghijklmno",
    }


def test_fixed_size_chunking_preserves_metadata_and_deterministic_ids():
    source = article()

    chunks = chunk_fixed_size(source, size=8, overlap=3)
    repeat = chunk_fixed_size(source, size=8, overlap=3)

    assert [chunk.text for chunk in chunks] == ["abcdefgh", "fghijklm", "klmno"]
    assert [chunk.id for chunk in chunks] == [chunk.id for chunk in repeat]
    assert [chunk.position for chunk in chunks] == [0, 1, 2]
    assert all(
        (chunk.article_id, chunk.language, chunk.topic_id)
        == ("kb-example-en", "en", "example")
        for chunk in chunks
    )


def test_chunking_rejects_invalid_size_and_overlap():
    source = article()

    try:
        chunk_fixed_size(source, size=0, overlap=0)
    except ValueError as error:
        assert "size" in str(error)
    else:
        raise AssertionError("Expected invalid chunk size to fail.")

    try:
        chunk_fixed_size(source, size=8, overlap=8)
    except ValueError as error:
        assert "overlap" in str(error)
    else:
        raise AssertionError("Expected invalid overlap to fail.")


def test_heading_chunking_keeps_heading_context():
    source = article(
        body="# Setup\nConnect your account.\n\n## Troubleshooting\nRefresh the token."
    )

    chunks = chunk_by_heading(source, size=100, overlap=10)

    assert len(chunks) == 2
    assert chunks[0].text.startswith("# Setup")
    assert chunks[1].text.startswith("## Troubleshooting")
    assert [chunk.position for chunk in chunks] == [0, 1]


def test_fake_embedder_is_stable_and_returns_usage():
    embedder = FakeEmbedder(vector_size=12)

    first = embedder.embed_texts(["same input", "another input"])
    second = embedder.embed_texts(["same input", "another input"])

    assert first.vectors == second.vectors
    assert all(len(vector) == 12 for vector in first.vectors)
    assert first.tokens > 0
    assert first.estimated_cost_usd == 0


def test_openai_embedder_uses_injected_client_and_records_cost():
    class Embeddings:
        def create(self, *, model, input):
            assert model == "test-embedding-model"
            assert input == ["first", "second"]
            return type(
                "Response",
                (),
                {
                    "data": [
                        type("Item", (), {"embedding": [0.1, 0.2]})(),
                        type("Item", (), {"embedding": [0.3, 0.4]})(),
                    ],
                    "usage": type("Usage", (), {"prompt_tokens": 9})(),
                },
            )()

    client = type("Client", (), {"embeddings": Embeddings()})()
    embedder = OpenAIEmbedder(
        model="test-embedding-model",
        vector_size=2,
        client_factory=lambda **kwargs: client,
        api_key="test-key",
        usd_per_1m_tokens=2.0,
    )

    result = embedder.embed_texts(["first", "second"])

    assert result.vectors == [[0.1, 0.2], [0.3, 0.4]]
    assert result.tokens == 9
    assert result.estimated_cost_usd == 0.000018


def test_local_embedder_loads_optional_model_only_on_first_use(monkeypatch):
    import sys
    from types import ModuleType

    calls = []

    class Model:
        def __init__(self, model_name):
            calls.append(model_name)

        def get_sentence_embedding_dimension(self):
            return 2

        def encode(self, texts, **kwargs):
            assert kwargs == {
                "normalize_embeddings": True,
                "convert_to_numpy": True,
            }
            return [[0.6, 0.8] for _ in texts]

    optional_module = ModuleType("sentence_transformers")
    optional_module.SentenceTransformer = Model
    monkeypatch.setitem(sys.modules, "sentence_transformers", optional_module)
    embedder = LocalMultilingualEmbedder(model_name="test-local", vector_size=2)

    assert calls == []
    result = embedder.embed_texts(["hello world"])

    assert calls == ["test-local"]
    assert result.vectors == [[0.6, 0.8]]
    assert result.tokens == 2
    assert result.estimated_cost_usd == 0


def test_qdrant_retriever_filters_language_and_deduplicates_articles(tmp_path):
    embedder = FakeEmbedder(vector_size=16)
    store = QdrantVectorStore(vector_size=embedder.vector_size, location=":memory:")
    retriever = Retriever(embedder, store)
    chunks = []
    for language in ("en", "de"):
        source = article(
            article_id=f"kb-example-{language}",
            language=language,
            body=("A useful account troubleshooting guide. " * 8),
        )
        chunks.extend(chunk_fixed_size(source, size=45, overlap=5))

    indexed_tokens, indexed_cost = retriever.index(chunks, batch_size=3)
    assert indexed_tokens > 0
    assert indexed_cost == 0
    result = retriever.retrieve(
        "account troubleshooting", top_k=5, language="de"
    )

    assert result.chunks
    assert all(item.language == "de" for item in result.chunks)
    assert len({item.article_id for item in result.chunks}) == len(result.chunks)
    assert all(item.article_id == "kb-example-de" for item in result.chunks)
    assert all(item.text for item in result.chunks)
    assert result.embedding_tokens > 0
    assert result.embedding_cost_usd == 0


def test_retriever_overfetches_chunks_to_return_unique_articles():
    embedder = FakeEmbedder(vector_size=16)
    store = QdrantVectorStore(vector_size=embedder.vector_size, location=":memory:")
    retriever = Retriever(embedder, store)
    chunks = []
    for index in range(3):
        chunks.extend(
            chunk_fixed_size(
                article(
                    article_id=f"kb-example-{index}",
                    language="en",
                    body=(f"Troubleshooting account issue {index}. " * 12),
                ),
                size=35,
                overlap=5,
            )
        )
    retriever.index(chunks)

    result = retriever.retrieve("account troubleshooting", top_k=3)

    assert len(result.chunks) == 3
    assert len({chunk.article_id for chunk in result.chunks}) == 3


def test_qdrant_accepts_an_on_disk_path(tmp_path):
    store = QdrantVectorStore(
        vector_size=8,
        location=str(tmp_path / "vectors"),
        collection_name="persisted",
    )

    store.close()
