"""Environment-backed configuration for model and local vector-store settings."""

from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CHAT_MODEL = os.getenv("TRIAGE_CHAT_MODEL", "gpt-4o-mini")
# Verify all configured rates against the provider's current pricing page before reporting cost.
CHAT_INPUT_USD_PER_1M_TOKENS = float(
    os.getenv("CHAT_INPUT_USD_PER_1M_TOKENS", "0.15")
)
CHAT_OUTPUT_USD_PER_1M_TOKENS = float(
    os.getenv("CHAT_OUTPUT_USD_PER_1M_TOKENS", "0.60")
)
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "fake")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_VECTOR_SIZE = int(os.getenv("EMBEDDING_VECTOR_SIZE", "1536"))
LARGE_EMBEDDING_MODEL = os.getenv(
    "LARGE_EMBEDDING_MODEL", "text-embedding-3-large"
)
LARGE_EMBEDDING_VECTOR_SIZE = int(
    os.getenv("LARGE_EMBEDDING_VECTOR_SIZE", "3072")
)
LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
LOCAL_EMBEDDING_VECTOR_SIZE = int(os.getenv("LOCAL_EMBEDDING_VECTOR_SIZE", "384"))
QDRANT_PATH = os.getenv("QDRANT_PATH", str(PROJECT_ROOT / "storage" / "qdrant"))
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "nimbus_kb")
VECTOR_STORE = os.getenv("VECTOR_STORE", "qdrant")
CHAT_FALLBACK_MODELS = tuple(
    value.strip() for value in os.getenv("CHAT_FALLBACK_MODELS", "").split(",") if value.strip()
)
LLM_CACHE_PATH = os.getenv("LLM_CACHE_PATH", str(PROJECT_ROOT / "storage" / "llm_cache.sqlite3"))
LLM_MAX_ATTEMPTS_PER_MODEL = int(os.getenv("LLM_MAX_ATTEMPTS_PER_MODEL", "2"))
LLM_TOTAL_TIME_BUDGET_SECONDS = float(os.getenv("LLM_TOTAL_TIME_BUDGET_SECONDS", "30"))
BATCH_CONCURRENCY = int(os.getenv("BATCH_CONCURRENCY", "4"))
API_KEY = os.getenv("API_KEY")
MAX_REQUEST_BYTES = int(os.getenv("MAX_REQUEST_BYTES", "16384"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "600"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))
# Verify this rate against the provider's current pricing page before reporting cost.
OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS = float(
    os.getenv("OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS", "0.02")
)
# Verify this rate against the provider's current pricing page before reporting cost.
OPENAI_LARGE_EMBEDDING_PRICE_USD_PER_1M_TOKENS = float(
    os.getenv("OPENAI_LARGE_EMBEDDING_PRICE_USD_PER_1M_TOKENS", "0.13")
)
