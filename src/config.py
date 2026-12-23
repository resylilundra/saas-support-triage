"""Environment-backed configuration for model and local vector-store settings."""

from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CHAT_MODEL = os.getenv("TRIAGE_CHAT_MODEL", "gpt-6-luna")
# Verify all configured rates against the provider's current pricing page before reporting cost.
CHAT_INPUT_USD_PER_1M_TOKENS = float(
    os.getenv("CHAT_INPUT_USD_PER_1M_TOKENS", "0.10")
)
CHAT_OUTPUT_USD_PER_1M_TOKENS = float(
    os.getenv("CHAT_OUTPUT_USD_PER_1M_TOKENS", "0.50")
)
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local")
# Fake vectors carry no meaning, so the API refuses them unless a demo opts in.
ALLOW_FAKE_EMBEDDINGS = os.getenv("ALLOW_FAKE_EMBEDDINGS", "").lower() in {"1", "true", "yes"}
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
    value.strip() for value in os.getenv("CHAT_FALLBACK_MODELS", "gpt-5.4-mini").split(",") if value.strip()
)
# Reviews drafts, so it should differ from CHAT_MODEL.
REVIEW_MODEL = os.getenv("REVIEW_MODEL", "gpt-5.4-mini")
ANSWER_MAX_REWRITES = int(os.getenv("ANSWER_MAX_REWRITES", "1"))
LLM_CACHE_PATH = os.getenv("LLM_CACHE_PATH", str(PROJECT_ROOT / "storage" / "llm_cache.sqlite3"))
LLM_MAX_ATTEMPTS_PER_MODEL = int(os.getenv("LLM_MAX_ATTEMPTS_PER_MODEL", "2"))
LLM_TOTAL_TIME_BUDGET_SECONDS = float(os.getenv("LLM_TOTAL_TIME_BUDGET_SECONDS", "30"))
LLM_REQUEST_TIMEOUT_SECONDS = float(os.getenv("LLM_REQUEST_TIMEOUT_SECONDS", "10"))
BATCH_CONCURRENCY = int(os.getenv("BATCH_CONCURRENCY", "4"))
API_KEY = os.getenv("API_KEY")
# Secret: anyone who has this URL can post to the channel.
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
# The request limit must fit a base64 screenshot, which is a third larger than the file.
MAX_REQUEST_BYTES = int(os.getenv("MAX_REQUEST_BYTES", "3000000"))
MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", "2000000"))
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
