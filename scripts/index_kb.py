"""Index the synthetic KB into a local Qdrant collection."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from src import config
from src.rag.chunk import chunk_by_heading, chunk_fixed_size
from src.rag.embed import FakeEmbedder, LocalMultilingualEmbedder, OpenAIEmbedder
from src.rag.retrieve import Retriever
from src.rag.store import QdrantVectorStore


def load_articles() -> list[dict[str, str]]:
    """Load all generated KB article files in stable path order."""
    articles = []
    for path in sorted((config.PROJECT_ROOT / "data" / "kb").glob("kb-*.json")):
        articles.append(json.loads(path.read_text(encoding="utf-8")))
    if not articles:
        raise FileNotFoundError("No KB article files found in data/kb.")
    return articles


def estimated_max_cost(texts: Sequence[str], usd_per_1m_tokens: float) -> float:
    """Estimate a conservative token upper bound using UTF-8 byte lengths."""
    byte_upper_bound = sum(len(text.encode("utf-8")) for text in texts)
    return byte_upper_bound * usd_per_1m_tokens / 1_000_000


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("fake", "openai", "local"))
    parser.add_argument("--strategy", choices=("fixed", "heading"), default="heading")
    parser.add_argument("--chunk-size", type=int, default=config.CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=config.CHUNK_OVERLAP)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--max-cost-usd", type=float, default=1.0)
    parser.add_argument("--qdrant-path", default=config.QDRANT_PATH)
    args = parser.parse_args(argv)
    provider = args.provider or config.EMBEDDING_PROVIDER

    articles = load_articles()
    chunker = chunk_fixed_size if args.strategy == "fixed" else chunk_by_heading
    chunks = [
        chunk
        for article in articles
        for chunk in chunker(article, size=args.chunk_size, overlap=args.overlap)
    ]
    if provider == "fake":
        embedder = FakeEmbedder()
    elif provider == "openai":
        estimated = estimated_max_cost(
            [chunk.text for chunk in chunks],
            config.OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS,
        )
        if estimated > args.max_cost_usd:
            parser.error(
                f"Estimated maximum cost ${estimated:.6f} exceeds "
                f"--max-cost-usd ${args.max_cost_usd:.6f}; no API call was made."
            )
        embedder = OpenAIEmbedder()
    else:
        embedder = LocalMultilingualEmbedder()

    store = QdrantVectorStore(
        vector_size=embedder.vector_size,
        location=args.qdrant_path,
        collection_name=config.QDRANT_COLLECTION,
    )
    retriever = Retriever(embedder, store)
    tokens, cost = retriever.index(chunks, batch_size=args.batch_size)
    print(
        f"Indexed {len(chunks)} chunks from {len(articles)} articles into "
        f"{config.QDRANT_COLLECTION}; embedding tokens={tokens}, "
        f"estimated cost=${cost:.6f}."
    )
    store.close()


if __name__ == "__main__":
    main()
