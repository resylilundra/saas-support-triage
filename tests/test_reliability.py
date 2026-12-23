import asyncio

import httpx
import openai
import pytest

from src.batch import run_batch
from src.factories import collection_name, make_embedder, make_vector_store
from src.llm_client import Extraction
from src.reliability import CachedFallbackExtractor, ResponseCache
from src.triage import TriagePipeline


class FakeExtractor:
    def __init__(self, response: Extraction | Exception) -> None:
        self.response = response
        self.calls = 0

    def extract(self, subject: str, body: str, *, feedback: str | None = None) -> Extraction:
        self.calls += 1
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def test_cache_persists_and_cached_calls_have_zero_cost(tmp_path):
    cache = ResponseCache(tmp_path / "cache.sqlite3")
    primary = FakeExtractor(Extraction('{"ok": true}', 8, 3))
    extractor = CachedFallbackExtractor([("primary", primary)], cache=cache)

    first = extractor.extract("subject", "body")
    second = extractor.extract("subject", "body")

    assert primary.calls == 1
    assert first.prompt_tokens == 8
    assert second.prompt_tokens == 0
    assert second.completion_tokens == 0
    assert second.cache_hit is True


def test_fallback_uses_next_model_after_transient_failure(tmp_path):
    primary = FakeExtractor(TimeoutError("timed out"))
    fallback = FakeExtractor(Extraction('{"ok": true}', 2, 1))
    extractor = CachedFallbackExtractor(
        [("primary", primary), ("fallback", fallback)],
        cache=ResponseCache(tmp_path / "cache.sqlite3"),
        max_attempts_per_model=1,
    )

    result = extractor.extract("subject", "body")

    assert primary.calls == 1
    assert fallback.calls == 1
    assert result.model == "fallback"
    assert result.fallback_used is True


def test_non_transient_failure_does_not_fallback(tmp_path):
    primary = FakeExtractor(ValueError("bad response"))
    fallback = FakeExtractor(Extraction('{"ok": true}', 2, 1))
    extractor = CachedFallbackExtractor(
        [("primary", primary), ("fallback", fallback)],
        cache=ResponseCache(tmp_path / "cache.sqlite3"),
        max_attempts_per_model=1,
    )

    with pytest.raises(ValueError, match="bad response"):
        extractor.extract("subject", "body")
    assert fallback.calls == 0


def test_batch_preserves_order_and_isolates_failures():
    async def worker(value: int) -> int:
        if value == 2:
            raise RuntimeError("broken")
        return value * 2

    results = asyncio.run(run_batch([1, 2, 3], worker, concurrency=2))

    assert results[0].value == 2
    assert isinstance(results[1].error, RuntimeError)
    assert results[2].value == 6


def test_embedding_factory_swaps_to_fake_provider():
    assert make_embedder("fake").model_name == "fake-sha256"
    with pytest.raises(ValueError, match="EMBEDDING_PROVIDER"):
        make_embedder("unknown")


def test_schema_feedback_advances_to_fallback_model(tmp_path):
    primary = FakeExtractor(Extraction('{"not": "triage"}', 1, 1))
    fallback = FakeExtractor(
        Extraction(
            '{"language":"en","issue_type":"bug","priority":"normal",'
            '"product_area":"api","summary":"API error."}',
            1,
            1,
        )
    )
    pipeline = TriagePipeline(
        CachedFallbackExtractor(
            [("primary", primary), ("fallback", fallback)],
            cache=ResponseCache(tmp_path / "cache.sqlite3"),
            max_attempts_per_model=1,
        ),
        max_validation_retries=1,
    )

    result = pipeline.triage({"id": "schema-fallback", "subject": "API", "body": "Error"})

    assert result.issue_type == "bug"
    assert primary.calls == 1
    assert fallback.calls == 1


REQUEST = httpx.Request("POST", "https://example.invalid")


@pytest.mark.parametrize(
    ("error", "primary_calls"),
    [
        (openai.APIConnectionError(request=REQUEST), 2),
        (openai.APITimeoutError(request=REQUEST), 2),
        (
            openai.NotFoundError(
                "model retired", response=httpx.Response(404, request=REQUEST), body=None
            ),
            1,
        ),
    ],
)
def test_backup_model_takes_over_on_real_sdk_errors(tmp_path, error, primary_calls):
    primary = FakeExtractor(error)
    fallback = FakeExtractor(Extraction("{}", 2, 1))
    extractor = CachedFallbackExtractor(
        [("primary", primary), ("fallback", fallback)],
        cache=ResponseCache(tmp_path / "cache.sqlite3"),
    )

    assert extractor.extract("subject", "body").model == "fallback"
    assert primary.calls == primary_calls


def test_each_embedding_model_gets_its_own_collection():
    names = {collection_name(make_embedder(name)) for name in ("fake", "local", "openai")}

    assert len(names) == 3


def test_searching_an_empty_index_is_an_error():
    embedder = make_embedder("fake")
    store = make_vector_store(embedder, location=":memory:")

    with pytest.raises(RuntimeError, match="index_kb"):
        store.search([0.0] * embedder.vector_size, limit=1)
