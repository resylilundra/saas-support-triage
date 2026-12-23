import base64
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError

from src.llm_client import Extraction
from src.rag.answer import AnswerGenerator
from src.rag.retrieve import RetrievalResult, RetrievedChunk
from src.triage import TriagePipeline
from src.vision import VisionObservation


class FakeExtractor:
    def extract(self, subject, body, *, feedback=None):
        return Extraction(
            json.dumps(
                {
                    "language": "en",
                    "issue_type": "bug",
                    "priority": "normal",
                    "product_area": "integrations",
                    "summary": "The connector stopped syncing.",
                }
            ),
            4,
            2,
        )


class FakeRetriever:
    def __init__(self):
        self.calls = []

    def retrieve(self, query, *, top_k, language):
        self.calls.append((query, top_k, language))
        chunk = RetrievedChunk(
            "f89e4da6-fc76-5c0b-aa89-5efde778cedf",
            "kb-integrations-en",
            "en",
            "integrations",
            0,
            "Reconnect the calendar integration.",
            0.9,
        )
        return RetrievalResult([chunk], 3, 0)


class FakeAnswerExtractor:
    def extract(self, subject, body, *, feedback=None):
        return Extraction(
            json.dumps(
                {
                    "draft": "Reconnect the calendar integration.",
                    "cited_article_ids": ["kb-integrations-en"],
                    "insufficient_context": False,
                }
            ),
            7,
            3,
        )


def build_client(*, api_key=None, max_request_bytes=16384):
    from api.main import create_app

    retriever = FakeRetriever()
    app = create_app(
        triage_pipeline=TriagePipeline(FakeExtractor()),
        retriever=retriever,
        answerer=AnswerGenerator(FakeAnswerExtractor()),
        api_key=api_key,
        max_request_bytes=max_request_bytes,
    )
    return TestClient(app), retriever


def test_health_and_triage_endpoint():
    client, _ = build_client()

    assert client.get("/health").json() == {"status": "ok"}
    response = client.post(
        "/triage",
        json={
            "id": "ticket-api-1",
            "subject": "Calendar sync stopped",
            "body": "The connector no longer updates events.",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["id"] == "ticket-api-1"
    assert result["issue_type"] == "bug"
    assert result["escalation_required"] is False


def test_answer_endpoint_returns_grounded_answer():
    client, retriever = build_client()
    response = client.post(
        "/answer",
        json={
            "id": "ticket-api-2",
            "subject": "Calendar sync stopped",
            "body": "The connector no longer updates events.",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["draft"] == "Reconnect the calendar integration."
    assert result["cited_article_ids"] == ["kb-integrations-en"]
    assert retriever.calls == [
        (
            "Calendar sync stopped\nThe connector no longer updates events.",
            5,
            "en",
        )
    ]


def test_escalation_endpoint_never_retrieves_or_drafts():
    class ForbiddenRetriever:
        def retrieve(self, *args, **kwargs):
            raise AssertionError("Escalation must short circuit retrieval.")

    class ForbiddenAnswerer:
        def generate(self, *args, **kwargs):
            raise AssertionError("Escalation must short circuit answer generation.")

    from api.main import create_app

    app = create_app(
        triage_pipeline=TriagePipeline(FakeExtractor()),
        retriever=ForbiddenRetriever(),
        answerer=ForbiddenAnswerer(),
    )
    client = TestClient(app)
    response = client.post(
        "/answer",
        json={
            "id": "incident-api",
            "subject": "Service down for everyone",
            "body": "Our whole team cannot access Nimbus.",
        },
    )

    assert response.status_code == 200
    assert response.json()["escalation_required"] is True
    assert response.json()["draft"] is None


def test_optional_api_key_and_unauthorized_request():
    client, _ = build_client(api_key="secret-test-key")
    ticket = {"id": "t", "subject": "Issue", "body": "Details"}

    assert client.post("/triage", json=ticket).status_code == 401
    response = client.post(
        "/triage",
        json=ticket,
        headers={"X-API-Key": "secret-test-key"},
    )
    assert response.status_code == 200


def test_request_size_limit_returns_413():
    client, _ = build_client(max_request_bytes=100)

    response = client.post(
        "/triage",
        json={"id": "too-large", "subject": "x" * 100, "body": "y" * 100},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Request body exceeds the configured size limit."


def test_invalid_content_length_returns_400():
    client, _ = build_client()

    response = client.post(
        "/triage",
        content=b"{}",
        headers={"content-type": "application/json", "content-length": "invalid"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Content-Length must be a non-negative integer."


def test_falsey_injected_pipeline_is_not_replaced(monkeypatch):
    class FalseyPipeline:
        def __bool__(self):
            return False

    pipeline = FalseyPipeline()
    monkeypatch.setattr(
        "api.main._default_dependencies",
        lambda: pytest.fail("Default dependencies should not be constructed."),
    )

    from api.main import create_app

    app = create_app(
        triage_pipeline=pipeline,
        retriever=FakeRetriever(),
        answerer=AnswerGenerator(FakeAnswerExtractor()),
    )

    assert app.state.triage_pipeline is pipeline


def test_validation_error_is_clear():
    client, _ = build_client()

    response = client.post(
        "/triage",
        json={"id": "missing-fields"},
    )

    assert response.status_code == 422


class FailingExtractor:
    def __init__(self, error):
        self.error = error

    def extract(self, subject, body, *, feedback=None):
        raise self.error


class ProviderError(Exception):
    """Stands in for SDK errors that are neither ValueError nor RuntimeError."""


def failing_client(error):
    from api.main import create_app

    return TestClient(
        create_app(
            triage_pipeline=TriagePipeline(FailingExtractor(error)),
            retriever=FakeRetriever(),
            answerer=AnswerGenerator(FakeAnswerExtractor()),
            api_key="",
        )
    )


@pytest.mark.parametrize(
    "error",
    [
        ValueError("bad output"),
        RuntimeError("no key"),
        TimeoutError("slow"),
        ProviderError("down"),
    ],
)
def test_triage_keeps_escalation_when_extraction_fails(error):
    response = failing_client(error).post(
        "/triage",
        json={
            "id": "incident-llm-down",
            "subject": "Service down for everyone",
            "body": "Our whole team cannot access Nimbus.",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["escalation_required"] is True
    assert result["send_to_oncall"] is True
    assert result["escalation_rule"] == "service_wide_outage"
    assert result["escalation_evidence"]
    assert result["issue_type"] is None


@pytest.mark.parametrize(
    ("error", "status"), [(ValueError("bad output"), 502), (RuntimeError("no key"), 503)]
)
def test_triage_failure_without_escalation_is_still_an_error(error, status):
    response = failing_client(error).post(
        "/triage",
        json={"id": "t", "subject": "Calendar sync", "body": "Events do not update."},
    )

    assert response.status_code == status


@pytest.mark.parametrize("route", ["/triage", "/answer"])
@pytest.mark.parametrize(
    "error", [OpenAIError("secret sk-fragment"), TimeoutError("budget exhausted")]
)
def test_provider_outage_returns_503_without_leaking_details(route, error):
    response = failing_client(error).post(
        route,
        json={"id": "t", "subject": "Calendar sync", "body": "Events do not update."},
    )

    assert response.status_code == 503
    assert type(error).__name__ in response.json()["detail"]
    assert "sk-fragment" not in response.text


PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nrest").decode()


class RecordingVision:
    def __init__(self):
        self.paths = []

    def extract(self, image_path):
        assert Path(image_path).read_bytes().startswith(b"\x89PNG")
        self.paths.append(Path(image_path))
        return VisionObservation("Error 429", "API", True)


def vision_client(vision):
    from api.main import create_app

    return TestClient(
        create_app(
            triage_pipeline=TriagePipeline(FakeExtractor(), vision_extractor=vision),
            retriever=FakeRetriever(),
            answerer=AnswerGenerator(FakeAnswerExtractor()),
            api_key="",
        )
    )


@pytest.mark.parametrize("route", ["/triage", "/answer"])
def test_screenshot_is_read_and_then_deleted(route):
    vision = RecordingVision()
    response = vision_client(vision).post(
        route,
        json={"id": "t", "subject": "API fails", "body": "Help", "image_base64": PNG},
    )

    assert response.status_code == 200
    assert len(vision.paths) == 1
    assert not vision.paths[0].exists()


@pytest.mark.parametrize(
    "image", ["not base64!", base64.b64encode(b"GIF89a").decode()]
)
def test_invalid_screenshot_is_rejected_but_never_hides_an_incident(image):
    client = vision_client(RecordingVision())
    ticket = {"id": "t", "subject": "Help", "image_base64": image}

    rejected = client.post("/triage", json={**ticket, "body": "Export fails."})
    incident = client.post("/triage", json={**ticket, "body": "Nobody can log in."})

    assert rejected.status_code == 422
    assert incident.status_code == 200
    assert incident.json()["send_to_oncall"] is True


def test_oversized_screenshot_is_rejected(monkeypatch):
    monkeypatch.setattr("api.main.config.MAX_IMAGE_BYTES", 5)

    response = vision_client(RecordingVision()).post(
        "/triage",
        json={"id": "t", "subject": "Help", "body": "Export", "image_base64": PNG},
    )

    assert response.status_code == 422


def test_api_refuses_fake_embeddings_unless_allowed(monkeypatch):
    from api import main

    monkeypatch.setattr(main.config, "EMBEDDING_PROVIDER", "fake")
    monkeypatch.setattr(main.config, "ALLOW_FAKE_EMBEDDINGS", False)

    with pytest.raises(RuntimeError, match="ALLOW_FAKE_EMBEDDINGS"):
        main._default_dependencies()


def test_demo_page_is_public_but_the_ticket_routes_stay_protected():
    client, _ = build_client(api_key="secret")

    page = client.get("/")

    assert page.status_code == 200
    assert "Send ticket" in page.text
    assert "default-src 'none'" in page.headers["content-security-policy"]
    ticket = {"id": "t", "subject": "s", "body": "b"}
    assert client.post("/answer", json=ticket).status_code == 401
    assert client.get("/docs").status_code == 401


def test_demo_page_never_inserts_untrusted_text_as_html():
    page = (Path(__file__).resolve().parents[1] / "api/static/index.html").read_text("utf-8")

    for unsafe in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert unsafe not in page
