import json

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from src.alerts import OnCallAlerter
from src.rag.answer import AnswerGenerator
from src.triage import TriagePipeline
from tests.test_api import FakeAnswerExtractor, FakeExtractor, FakeRetriever


URL = "https://hooks.slack.example/services/SECRET-PATH"
OUTAGE = ("t-1", "Service down for everyone", "Our whole team cannot access Nimbus.")


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr("src.alerts.time.sleep", lambda seconds: None)


def build(*outcomes, **kwargs):
    """Return an alerter whose requests yield the given statuses or exceptions."""
    remaining, requests = list(outcomes), []

    def handle(request):
        requests.append(json.loads(request.content)["text"])
        outcome = remaining.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return httpx.Response(outcome)

    client = httpx.Client(transport=httpx.MockTransport(handle))
    return OnCallAlerter(URL, client=client, **kwargs), requests


def test_incident_is_sent_without_customer_text():
    alerter, requests = build(200)

    status = alerter.alert_if_needed(
        "<!channel> t-9", "Key leaked", "Our API key nk_live_12345 is in a public repository."
    )

    assert status == "sent"
    assert "Leaked credential" in requests[0]
    assert "nk_live_12345" not in requests[0]
    assert "<!channel>" not in requests[0]


def test_normal_ticket_sends_nothing():
    alerter, requests = build()

    assert alerter.alert_if_needed("t-2", "Invoice", "Where is my invoice?") == "not_needed"
    assert requests == []


@pytest.mark.parametrize(
    ("outcomes", "status", "calls"),
    [
        ((500, 200), "sent", 2),
        ((429, 200), "sent", 2),
        ((httpx.ConnectError("down"), 200), "sent", 2),
        ((httpx.ReadTimeout("slow"), 503), "failed", 2),
        ((404,), "failed", 1),
    ],
)
def test_delivery_problems_are_retried_and_never_raise(outcomes, status, calls, capfd):
    alerter, requests = build(*outcomes)

    assert alerter.alert_if_needed(*OUTAGE) == status
    assert len(requests) == calls
    assert "SECRET-PATH" not in "".join(capfd.readouterr())


def test_repeats_are_suppressed_but_new_or_failed_incidents_are_not():
    alerter, requests = build(503, 503, 200, 200)

    assert alerter.alert_if_needed(*OUTAGE) == "failed"
    assert alerter.alert_if_needed(*OUTAGE) == "sent"
    assert alerter.alert_if_needed(*OUTAGE) == "already_sent"
    assert alerter.alert_if_needed("t-1", "Again", "The service is down for everyone.") == "sent"
    assert len(requests) == 4


def test_same_incident_alerts_again_after_the_window():
    alerter, requests = build(200, 200, repeat_after_seconds=0)

    assert [alerter.alert_if_needed(*OUTAGE) for _ in range(2)] == ["sent", "sent"]


def test_missing_webhook_is_reported_and_insecure_one_is_refused():
    assert OnCallAlerter("").alert_if_needed(*OUTAGE) == "not_configured"
    with pytest.raises(ValueError) as error:
        OnCallAlerter("http://hooks.slack.example/SECRET-PATH")
    assert "SECRET-PATH" not in str(error.value)


@pytest.mark.parametrize("route", ["/triage", "/answer"])
@pytest.mark.parametrize(("slack", "expected"), [((200,), "sent"), ((500, 500), "failed")])
def test_api_alerts_before_the_model_and_still_returns_routing(route, slack, expected):
    alerter, requests = build(*slack)

    class BrokenModel:
        def extract(self, *args, **kwargs):
            assert requests, "The alert must be sent before the model is called."
            raise TimeoutError

    app = create_app(
        triage_pipeline=TriagePipeline(BrokenModel()),
        retriever=FakeRetriever(),
        answerer=AnswerGenerator(FakeAnswerExtractor()),
        alerter=alerter,
    )
    response = TestClient(app).post(
        route, json=dict(zip(("id", "subject", "body"), OUTAGE, strict=True))
    )

    assert response.status_code == 200
    assert response.json()["send_to_oncall"] is True
    assert response.json()["alert_status"] == expected


def test_api_reports_not_needed_for_a_normal_ticket():
    alerter, _ = build()
    app = create_app(
        triage_pipeline=TriagePipeline(FakeExtractor()),
        retriever=FakeRetriever(),
        answerer=AnswerGenerator(FakeAnswerExtractor()),
        alerter=alerter,
    )
    ticket = {"id": "t", "subject": "Sync stopped", "body": "No new events."}

    assert TestClient(app).post("/answer", json=ticket).json()["alert_status"] == "not_needed"
