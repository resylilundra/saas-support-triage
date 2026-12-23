"""Configuration-backed provider construction at application boundaries."""

from __future__ import annotations

import re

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


def collection_name(embedder: Embedder) -> str:
    """Name a collection per model, since vectors from two models are not comparable."""
    model = re.sub(r"[^a-z0-9]+", "-", embedder.model_name.lower()).strip("-")
    return f"{config.QDRANT_COLLECTION}-{model}-{embedder.vector_size}"


def make_vector_store(
    embedder: Embedder,
    store_name: str | None = None,
    *,
    location: str | None = None,
) -> VectorStore:
    """Build the configured vector store without coupling API wiring to Qdrant."""
    selected = store_name or config.VECTOR_STORE
    if selected != "qdrant":
        raise ValueError("VECTOR_STORE must be: qdrant.")
    return QdrantVectorStore(
        vector_size=embedder.vector_size,
        location=location or config.QDRANT_PATH,
        collection_name=collection_name(embedder),
    )
