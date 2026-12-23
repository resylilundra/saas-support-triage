"""Tell the on-call engineer about an escalated ticket through a Slack webhook."""

from __future__ import annotations

import hashlib
import logging
import time

import httpx

from . import config
from .escalation import check_escalation
from .structured_logging import configure_json_logging


LOGGER = logging.getLogger(__name__)
configure_json_logging(LOGGER)
# httpx logs full URLs at INFO, and a Slack webhook URL is itself a secret.
logging.getLogger("httpx").setLevel(logging.WARNING)

RULE_LABELS = {
    "service_wide_outage": "Service-wide outage",
    "data_exposure": "Customer data exposure",
    "credential_leak": "Leaked credential",
}


def _escape(text: str) -> str:
    """Stop client-supplied IDs from adding Slack mentions or links."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class OnCallAlerter:
    """Send at most one alert per incident; never raise, so routing still returns."""

    def __init__(
        self,
        webhook_url: str | None = None,
        *,
        client: httpx.Client | None = None,
        attempts: int = 2,
        repeat_after_seconds: float = 3600,
    ) -> None:
        if webhook_url and not webhook_url.startswith("https://"):
            raise ValueError("SLACK_WEBHOOK_URL must start with https://.")
        if attempts < 1:
            raise ValueError("attempts must be at least 1.")
        self._webhook_url = webhook_url
        self._client = client or httpx.Client(timeout=3)
        self._attempts = attempts
        self._repeat_after = repeat_after_seconds
        self._sent: dict[str, float] = {}

    def alert_if_needed(self, ticket_id: str, subject: str, body: str) -> str:
        """Return not_needed, not_configured, sent, already_sent, or failed."""
        text = f"{subject}\n{body}"
        route = check_escalation(text)
        if not route.escalate:
            return "not_needed"
        status = self._alert(ticket_id, str(route.rule), text)
        LOGGER.log(
            logging.INFO if status in {"sent", "already_sent"} else logging.ERROR,
            "oncall_alert",
            extra={"alert_status": status, "escalation_rule": route.rule},
        )
        return status

    def _alert(self, ticket_id: str, rule: str, text: str) -> str:
        if not self._webhook_url:
            return "not_configured"
        now = time.monotonic()
        # The text is part of the key, so a reused ID cannot hide a new incident.
        # Two simultaneous requests may both alert; a duplicate beats a miss.
        key = hashlib.sha256(f"{ticket_id}\0{rule}\0{text}".encode("utf-8")).hexdigest()
        self._sent = {k: t for k, t in self._sent.copy().items() if now - t < self._repeat_after}
        if key in self._sent:
            return "already_sent"
        # Customer text is left out: it may contain the leaked secret or personal data.
        message = (
            f":rotating_light: {RULE_LABELS.get(rule, rule)}\n"
            f"Ticket: {_escape(ticket_id)}\nOpen the ticket for details."
        )
        for attempt in range(self._attempts):
            if attempt:
                time.sleep(0.25)
            try:
                response = self._client.post(self._webhook_url, json={"text": message})
            except httpx.HTTPError:
                continue
            if response.status_code == 200:
                self._sent[key] = now
                return "sent"
            if response.status_code != 429 and response.status_code < 500:
                break  # A wrong or revoked webhook will not recover on retry.
        return "failed"


def default_alerter() -> OnCallAlerter:
    return OnCallAlerter(config.SLACK_WEBHOOK_URL)
