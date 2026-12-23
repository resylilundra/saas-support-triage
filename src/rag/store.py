"""Small vector-store protocol and local Qdrant implementation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Sequence

from .chunk import Chunk


@dataclass(frozen=True)
class StoreHit:
    id: str
    score: float
    payload: dict[str, Any]


class VectorStore(Protocol):
    vector_size: int

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None: ...

    def search(
        self,
        vector: Sequence[float],
        *,
        limit: int,
        language: str | None = None,
    ) -> list[StoreHit]: ...


class QdrantVectorStore:
    """Qdrant local-mode store; no external server is required."""

    def __init__(
        self,
        *,
        vector_size: int,
        location: str = ":memory:",
        collection_name: str = "nimbus_kb",
        client: Any | None = None,
    ) -> None:
        if vector_size < 1:
            raise ValueError("Vector size must be at least 1.")
        try:
            from qdrant_client import QdrantClient, models
        except ImportError as error:
            raise RuntimeError(
                "qdrant-client is required for local vector storage. "
                "Install dependencies from requirements.txt."
            ) from error

        self.vector_size = vector_size
        self.collection_name = collection_name
        self._models = models
        if client is not None:
            self._client = client
        elif location == ":memory:":
            self._client = QdrantClient(location=location)
        else:
            self._client = QdrantClient(path=location)
        if not self._client.collection_exists(collection_name):
            self._client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("Chunk and embedding counts must match.")
        if any(len(vector) != self.vector_size for vector in vectors):
            raise ValueError("Embedding vector size differs from collection size.")
        points = [
            self._models.PointStruct(
                id=chunk.id,
                vector=list(vector),
                payload={
                    "article_id": chunk.article_id,
                    "language": chunk.language,
                    "topic_id": chunk.topic_id,
                    "position": chunk.position,
                    "text": chunk.text,
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        if points:
            self._client.upsert(
                collection_name=self.collection_name,
                points=points,
                wait=True,
            )

    def search(
        self,
        vector: Sequence[float],
        *,
        limit: int,
        language: str | None = None,
    ) -> list[StoreHit]:
        if limit < 1:
            raise ValueError("Search limit must be at least 1.")
        if len(vector) != self.vector_size:
            raise ValueError("Query vector size differs from collection size.")
        query_filter = None
        if language is not None:
            query_filter = self._models.Filter(
                must=[
                    self._models.FieldCondition(
                        key="language",
                        match=self._models.MatchValue(value=language),
                    )
                ]
            )
        if self._client.count(self.collection_name).count == 0:
            raise RuntimeError(
                "The knowledge base index is empty. Build it with: "
                "python -m scripts.index_kb"
            )
        response = self._client.query_points(
            collection_name=self.collection_name,
            query=list(vector),
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )
        return [
            StoreHit(
                id=str(point.id),
                score=float(point.score),
                payload=dict(point.payload or {}),
            )
            for point in response.points
        ]

    def close(self) -> None:
        """Close the local Qdrant client."""
        self._client.close()
