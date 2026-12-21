"""Configuration-backed provider construction at application boundaries."""

from __future__ import annotations

from . import config
from .rag.embed import Embedder, FakeEmbedder, LocalMultilingualEmbedder, OpenAIEmbedder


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
