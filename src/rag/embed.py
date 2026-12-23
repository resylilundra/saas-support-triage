"""Embedding providers with usage and cost accounting."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Any, Protocol, Sequence

from .. import config


@dataclass(frozen=True)
class EmbeddingBatch:
    vectors: list[list[float]]
    tokens: int
    estimated_cost_usd: float


class Embedder(Protocol):
    model_name: str
    vector_size: int

    def embed_texts(self, texts: Sequence[str]) -> EmbeddingBatch: ...


class FakeEmbedder:
    """Deterministic, hash-based embedder for offline tests and demos."""

    def __init__(self, *, vector_size: int = 64) -> None:
        if vector_size < 1:
            raise ValueError("Vector size must be at least 1.")
        self.model_name = "fake-sha256"
        self.vector_size = vector_size

    def embed_texts(self, texts: Sequence[str]) -> EmbeddingBatch:
        vectors = []
        for text in texts:
            seed = text.encode("utf-8")
            values = []
            counter = 0
            while len(values) < self.vector_size:
                digest = hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
                values.extend((byte / 127.5) - 1.0 for byte in digest)
                counter += 1
            vector = values[: self.vector_size]
            norm = sum(value * value for value in vector) ** 0.5 or 1.0
            vectors.append([value / norm for value in vector])
        tokens = sum(max(1, len(text.split())) for text in texts)
        return EmbeddingBatch(vectors, tokens, 0.0)


class OpenAIEmbedder:
    """OpenAI embeddings adapter with injectable client construction."""

    def __init__(
        self,
        *,
        model: str = config.EMBEDDING_MODEL,
        vector_size: int = config.EMBEDDING_VECTOR_SIZE,
        api_key: str | None = None,
        client_factory: Any | None = None,
        usd_per_1m_tokens: float = config.OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS,
    ) -> None:
        if vector_size < 1:
            raise ValueError("Vector size must be at least 1.")
        self.model_name = model
        self.vector_size = vector_size
        self._api_key = api_key
        self._client_factory = client_factory
        self._client: Any | None = None
        self.usd_per_1m_tokens = usd_per_1m_tokens

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        factory = self._client_factory
        if factory is None:
            try:
                from openai import OpenAI
            except ImportError as error:
                raise RuntimeError(
                    "The openai package is required for OpenAI embeddings."
                ) from error
            factory = OpenAI
        api_key = self._api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is missing for embedding requests.")
        self._client = factory(api_key=api_key)
        return self._client

    def embed_texts(self, texts: Sequence[str]) -> EmbeddingBatch:
        if not texts:
            return EmbeddingBatch([], 0, 0.0)
        response = self._get_client().embeddings.create(
            model=self.model_name,
            input=list(texts),
        )
        data = sorted(response.data, key=lambda item: getattr(item, "index", 0))
        vectors = [list(item.embedding) for item in data]
        if len(vectors) != len(texts):
            raise ValueError("Embedding response count did not match request count.")
        if any(len(vector) != self.vector_size for vector in vectors):
            raise ValueError(
                "Embedding response vector size differs from configured vector size."
            )
        if response.usage is None:
            raise ValueError("Embedding response did not include token usage.")
        tokens = response.usage.prompt_tokens
        cost = tokens * self.usd_per_1m_tokens / 1_000_000
        return EmbeddingBatch(vectors, tokens, cost)


class LocalMultilingualEmbedder:
    """Lazy optional adapter for sentence-transformers multilingual models."""

    def __init__(
        self,
        *,
        model_name: str = config.LOCAL_EMBEDDING_MODEL,
        vector_size: int = config.LOCAL_EMBEDDING_VECTOR_SIZE,
    ) -> None:
        self.model_name = model_name
        self.vector_size = vector_size
        self._model: Any | None = None

    def _get_model(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as error:
                raise RuntimeError(
                    "Optional local embeddings require sentence-transformers. "
                    "Install it from requirements-experiments.txt."
                ) from error
            self._model = SentenceTransformer(self.model_name)
            actual_size = self._model.get_sentence_embedding_dimension()
            if actual_size != self.vector_size:
                raise ValueError(
                    f"Configured local vector size {self.vector_size} does not match "
                    f"model output size {actual_size}."
                )
        return self._model

    def embed_texts(self, texts: Sequence[str]) -> EmbeddingBatch:
        if not texts:
            return EmbeddingBatch([], 0, 0.0)
        vectors = self._get_model().encode(
            list(texts), normalize_embeddings=True, convert_to_numpy=True
        )
        return EmbeddingBatch(
            [list(map(float, vector)) for vector in vectors],
            sum(max(1, len(text.split())) for text in texts),
            0.0,
        )
