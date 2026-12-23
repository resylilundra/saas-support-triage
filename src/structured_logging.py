"""Privacy-preserving JSON logging helpers for request-level observability."""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any


class JsonFormatter(logging.Formatter):
    """Render known request fields as a single JSON object per log line."""

    _fields = (
        "request_id", "model", "tokens_in", "tokens_out", "latency_ms",
        "cost_usd", "cache_hit", "retries", "fallback_used", "outcome",
        "ticket_hash", "ticket_length", "error_type", "alert_status", "escalation_rule",
    )

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {"level": record.levelname, "event": record.getMessage()}
        payload.update(
            {field: getattr(record, field) for field in self._fields if hasattr(record, field)}
        )
        return json.dumps(payload, sort_keys=True)


def configure_json_logging(logger: logging.Logger) -> None:
    """Attach one JSON handler for application request telemetry."""
    if any(isinstance(handler.formatter, JsonFormatter) for handler in logger.handlers):
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def ticket_metadata(ticket: dict[str, Any]) -> dict[str, Any]:
    """Return safe ticket identifiers without logging untrusted ticket text."""
    text = f"{ticket.get('subject', '')}\n{ticket.get('body', '')}"
    return {"ticket_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(), "ticket_length": len(text)}
