"""Environment-backed configuration for model and local vector-store settings."""

from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CHAT_MODEL = os.getenv("TRIAGE_CHAT_MODEL", "gpt-4o-mini")
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "fake")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_VECTOR_SIZE = int(os.getenv("EMBEDDING_VECTOR_SIZE", "1536"))
LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
LOCAL_EMBEDDING_VECTOR_SIZE = int(os.getenv("LOCAL_EMBEDDING_VECTOR_SIZE", "384"))
QDRANT_PATH = os.getenv("QDRANT_PATH", str(PROJECT_ROOT / "storage" / "qdrant"))
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "nimbus_kb")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "600"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))
# Verify this rate against the provider's current pricing page before reporting cost.
OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS = float(
    os.getenv("OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS", "0.02")
)
