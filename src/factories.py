"""Configuration-backed provider construction at application boundaries."""

from __future__ import annotations

from . import config
from .rag.embed import Embedder, FakeEmbedder, LocalMultilingualEmbedder, OpenAIEmbedder
from .rag.store import QdrantVectorStore, VectorStore


def make_embedder(provider: str | None = None) -> Embedder:
    """Return the configured embedding provider without coupling callers to SDKs."""
    selected = provider or config.EMBEDDING_PROVIDER
    if selected == "fake":
        return FakeEmbedder()
    if selected == "openai":
        return OpenAIEmbedder()
    if selected == "local":
        return LocalMultilingualEmbedder()
    raise ValueError("EMBEDDING_PROVIDER must be one of: fake, openai, local.")


def make_vector_store(embedder: Embedder, store_name: str | None = None) -> VectorStore:
    """Build the configured vector store without coupling API wiring to Qdrant."""
    selected = store_name or config.VECTOR_STORE
    if selected != "qdrant":
        raise ValueError("VECTOR_STORE must be: qdrant.")
    return QdrantVectorStore(
        vector_size=embedder.vector_size,
        location=config.QDRANT_PATH,
        collection_name=config.QDRANT_COLLECTION,
    )
