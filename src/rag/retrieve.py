"""Embedding-backed indexing and retrieval with article-level deduplication."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .chunk import Chunk
from .embed import Embedder
from .store import VectorStore


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    article_id: str
    language: str
    topic_id: str
    position: int
    text: str
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]
    embedding_tokens: int
    embedding_cost_usd: float


class Retriever:
    """Index article chunks and retrieve the best unique articles for a query."""

    def __init__(self, embedder: Embedder, store: VectorStore) -> None:
        if embedder.vector_size != store.vector_size:
            raise ValueError("Embedder and vector store dimensions must match.")
        self.embedder = embedder
        self.store = store

    def index(self, chunks: Sequence[Chunk], *, batch_size: int = 64) -> tuple[int, float]:
        if batch_size < 1:
            raise ValueError("Batch size must be at least 1.")
        total_tokens = 0
        total_cost = 0.0
        for offset in range(0, len(chunks), batch_size):
            batch = chunks[offset : offset + batch_size]
            embeddings = self.embedder.embed_texts([chunk.text for chunk in batch])
            self.store.upsert(batch, embeddings.vectors)
            total_tokens += embeddings.tokens
            total_cost += embeddings.estimated_cost_usd
        return total_tokens, total_cost

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 5,
        language: str | None = None,
    ) -> RetrievalResult:
        if top_k < 1:
            raise ValueError("top_k must be at least 1.")
        embedded = self.embedder.embed_texts([query])
        hits = self.store.search(
            embedded.vectors[0],
            # Multiple chunks from one article can occupy the nearest ranks.
            # Over-fetch before article-level deduplication so callers receive
            # the requested number of unique articles when the store has them.
            limit=top_k * 8,
            language=language,
        )
        results = []
        seen_articles: set[str] = set()
        for hit in hits:
            payload = hit.payload
            article_id = payload["article_id"]
            if article_id in seen_articles:
                continue
            seen_articles.add(article_id)
            results.append(
                RetrievedChunk(
                    chunk_id=hit.id,
                    article_id=article_id,
                    language=payload["language"],
                    topic_id=payload["topic_id"],
                    position=payload["position"],
                    text=payload["text"],
                    score=hit.score,
                )
            )
            if len(results) == top_k:
                break
        return RetrievalResult(
            chunks=results,
            embedding_tokens=embedded.tokens,
            embedding_cost_usd=embedded.estimated_cost_usd,
        )
