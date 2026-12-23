"""Offline-safe cache, retry, fallback, and structured telemetry for LLM calls."""

from __future__ import annotations

import hashlib
import json
import logging
import random
import sqlite3
import time
from pathlib import Path
from typing import Sequence

from openai import APIConnectionError

from . import config
from .llm_client import Extraction, Extractor, LLMExtractor


LOGGER = logging.getLogger(__name__)
PROMPT_VERSION = "5"
SCHEMA_VERSION = "1"


class ResponseCache:
    """SQLite response cache keyed by all prompt-affecting inputs."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, payload TEXT NOT NULL, prompt_tokens INTEGER NOT NULL, completion_tokens INTEGER NOT NULL, model TEXT NOT NULL, created_at REAL NOT NULL)"
            )

    @staticmethod
    def key(*, model: str, subject: str, body: str, feedback: str | None) -> str:
        value = json.dumps(
            {
                "model": model,
                "subject": subject,
                "body": body,
                "feedback": feedback,
                "prompt_version": PROMPT_VERSION,
                "schema_version": SCHEMA_VERSION,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Extraction | None:
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                "SELECT payload, model FROM responses WHERE key = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        return Extraction(row[0], 0, 0, model=row[1], cache_hit=True)

    def put(self, key: str, extraction: Extraction) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "INSERT OR REPLACE INTO responses VALUES (?, ?, ?, ?, ?, ?)",
                (key, extraction.payload, extraction.prompt_tokens, extraction.completion_tokens, extraction.model, time.time()),
            )


def _is_transient(error: Exception) -> bool:
    status = getattr(error, "status_code", None)
    return isinstance(error, (TimeoutError, ConnectionError, APIConnectionError)) or status == 429 or (isinstance(status, int) and status >= 500)


class CachedFallbackExtractor:
    """Retry transient provider failures, then use the next configured model."""

    def __init__(
        self,
        extractors: Sequence[tuple[str, Extractor]],
        *,
        cache: ResponseCache,
        max_attempts_per_model: int = 2,
        total_time_budget_seconds: float = 30.0,
    ) -> None:
        if not extractors:
            raise ValueError("At least one extractor is required.")
        self.extractors = list(extractors)
        self.model = self.extractors[0][0]
        self.cache = cache
        self.max_attempts_per_model = max_attempts_per_model
        self.total_time_budget_seconds = total_time_budget_seconds

    def extract(self, subject: str, body: str, *, feedback: str | None = None) -> Extraction:
        started = time.monotonic()
        last_error: Exception | None = None
        # A validation correction means the previous model produced an invalid
        # structured response. Advance to the next configured model if one is
        # available instead of repeatedly paying for the same bad contract.
        first_model = 1 if feedback and len(self.extractors) > 1 else 0
        for model_index, (model, extractor) in enumerate(self.extractors[first_model:], first_model):
            key = self.cache.key(model=model, subject=subject, body=body, feedback=feedback)
            cached = self.cache.get(key)
            if cached:
                LOGGER.info("llm_request", extra={"model": model, "cache_hit": True, "ticket_hash": hashlib.sha256(body.encode()).hexdigest(), "ticket_length": len(body), "cost_usd": 0.0})
                return cached
            for attempt in range(self.max_attempts_per_model):
                if time.monotonic() - started >= self.total_time_budget_seconds:
                    raise TimeoutError("LLM total time budget exhausted.")
                try:
                    result = extractor.extract(subject, body, feedback=feedback)
                    result = Extraction(result.payload, result.prompt_tokens, result.completion_tokens, model=model, cache_hit=False, fallback_used=model_index > 0)
                    self.cache.put(key, result)
                    LOGGER.info("llm_request", extra={"model": model, "cache_hit": False, "fallback_used": model_index > 0, "retries": attempt, "ticket_hash": hashlib.sha256(body.encode()).hexdigest(), "ticket_length": len(body)})
                    return result
                except Exception as error:
                    last_error = error
                    if getattr(error, "status_code", None) == 404:
                        break  # The model was retired or is unavailable to this key.
                    if not _is_transient(error):
                        raise
                    if attempt + 1 < self.max_attempts_per_model:
                        time.sleep(min(0.25 * (2**attempt) + random.random() * 0.05, 1.0))
            LOGGER.warning("llm_fallback", extra={"model": model, "ticket_hash": hashlib.sha256(body.encode()).hexdigest(), "ticket_length": len(body)})
        assert last_error is not None
        raise last_error


def default_extractor(
    *, system_prompt: str | None = None, models: Sequence[str] | None = None
) -> CachedFallbackExtractor:
    """Build the configured model chain used by application entry points."""
    if models is None:
        models = (config.CHAT_MODEL, *config.CHAT_FALLBACK_MODELS)
    # This wrapper owns retries, so the SDK must not add its own on top.
    kwargs = {"system_prompt": system_prompt} if system_prompt else {}
    return CachedFallbackExtractor(
        [(model, LLMExtractor(model=model, max_retries=0, **kwargs)) for model in models],
        cache=ResponseCache(config.LLM_CACHE_PATH),
        max_attempts_per_model=config.LLM_MAX_ATTEMPTS_PER_MODEL,
        total_time_budget_seconds=config.LLM_TOTAL_TIME_BUDGET_SECONDS,
    )
