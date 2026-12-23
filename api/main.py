"""FastAPI endpoints for deterministic triage and grounded answers."""

from __future__ import annotations

import base64
import binascii
import hmac
import logging
import tempfile
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from openai import OpenAIError
from pydantic import BaseModel, ConfigDict, Field

from src import config
from src.alerts import OnCallAlerter, default_alerter
from src.escalation import check_escalation
from src.factories import make_embedder, make_vector_store
from src.rag.answer import AnswerGenerator, TriageAnswerResult, triage_and_answer
from src.rag.quality import QualityControlledAnswerer
from src.rag.retrieve import Retriever
from src.triage import TriagePipeline
from src.structured_logging import configure_json_logging, ticket_metadata
from src.vision import OpenAIVisionExtractor


LOGGER = logging.getLogger(__name__)
configure_json_logging(LOGGER)
# The SDK's errors, and our own time budget, are not RuntimeErrors.
PROVIDER_ERRORS = (OpenAIError, TimeoutError, ConnectionError)


DEMO_PAGE = Path(__file__).resolve().parent / "static" / "index.html"
# The page itself holds no data, so only the ticket routes need the API key.
PUBLIC_PATHS = {"/", "/health"}


class TicketRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=128)
    subject: str = Field(min_length=1, max_length=1000)
    body: str = Field(max_length=12000)
    image_base64: str | None = Field(
        default=None, description="Optional PNG or JPEG screenshot, base64-encoded."
    )


class TriageResponse(BaseModel):
    """Triage result; extracted fields are null if an escalation outlived the LLM."""

    id: str
    language: str | None
    issue_type: str | None
    priority: str | None
    product_area: str | None
    summary: str | None
    escalation_required: bool
    escalation_rule: str | None
    escalation_evidence: str | None
    send_to_oncall: bool
    prompt_tokens: int
    completion_tokens: int
    extraction_error: str | None = None
    alert_status: str | None = None


class AnswerResponse(BaseModel):
    id: str
    escalation_required: bool
    escalation_rule: str | None
    escalation_evidence: str | None
    send_to_oncall: bool
    triage: TriageResponse | None
    draft: str | None
    cited_article_ids: list[str]
    insufficient_context: bool
    embedding_tokens: int
    embedding_cost_usd: float
    needs_human_review: bool
    quality_check: str
    quality_reason: str | None
    rewrites: int
    alert_status: str


IMAGE_SIGNATURES = {b"\x89PNG\r\n\x1a\n": ".png", b"\xff\xd8\xff": ".jpg"}


def _decode_image(encoded: str) -> tuple[bytes, str]:
    """Return image bytes and a suffix taken from the content, not from the client."""
    try:
        content = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ValueError("image_base64 is not valid base64.") from error
    if len(content) > config.MAX_IMAGE_BYTES:
        raise ValueError(f"The image exceeds {config.MAX_IMAGE_BYTES} bytes.")
    for signature, suffix in IMAGE_SIGNATURES.items():
        if content.startswith(signature):
            return content, suffix
    raise ValueError("The image must be a PNG or JPEG file.")


@contextmanager
def _pipeline_ticket(ticket: TicketRequest) -> Iterator[dict[str, Any]]:
    """Yield a pipeline ticket, keeping any screenshot on disk only for the request."""
    data = ticket.model_dump(exclude={"image_base64"})
    if ticket.image_base64 is None:
        yield data
        return
    try:
        content, suffix = _decode_image(ticket.image_base64)
    except ValueError as error:
        # A broken attachment must not hide an incident from on-call.
        if check_escalation(f"{ticket.subject}\n{ticket.body}").escalate:
            yield data
            return
        raise HTTPException(status_code=422, detail=str(error)) from error
    with tempfile.TemporaryDirectory(prefix="nimbus-") as directory:
        path = Path(directory) / f"screenshot{suffix}"
        path.write_bytes(content)
        yield {**data, "image_path": str(path)}


def _default_dependencies() -> tuple[TriagePipeline, Retriever, QualityControlledAnswerer]:
    if config.EMBEDDING_PROVIDER == "fake" and not config.ALLOW_FAKE_EMBEDDINGS:
        raise RuntimeError(
            "EMBEDDING_PROVIDER=fake returns meaningless search results. Use local or "
            "openai, or set ALLOW_FAKE_EMBEDDINGS=true for an offline demo."
        )
    triage_pipeline = TriagePipeline(vision_extractor=OpenAIVisionExtractor())
    embedder = make_embedder()
    store = make_vector_store(embedder)
    return triage_pipeline, Retriever(embedder, store), QualityControlledAnswerer()


def create_app(
    *,
    triage_pipeline: TriagePipeline | None = None,
    retriever: Retriever | None = None,
    answerer: AnswerGenerator | QualityControlledAnswerer | None = None,
    alerter: OnCallAlerter | None = None,
    api_key: str | None = None,
    max_request_bytes: int = config.MAX_REQUEST_BYTES,
) -> FastAPI:
    """Create an API with injectable pipeline components for offline tests."""
    if max_request_bytes < 1:
        raise ValueError("max_request_bytes must be positive.")
    if any(
        component is None
        for component in (triage_pipeline, retriever, answerer)
    ):
        defaults = _default_dependencies()
        if triage_pipeline is None:
            triage_pipeline = defaults[0]
        if retriever is None:
            retriever = defaults[1]
        if answerer is None:
            answerer = defaults[2]

    app = FastAPI(title="Nimbus Support Triage API", version="1.0.0")
    app.state.triage_pipeline = triage_pipeline
    app.state.retriever = retriever
    app.state.answerer = answerer
    app.state.alerter = alerter if alerter is not None else default_alerter()
    required_api_key = config.API_KEY if api_key is None else api_key

    @app.middleware("http")
    async def enforce_request_controls(request: Request, call_next: Any) -> Any:
        if request.url.path not in PUBLIC_PATHS and required_api_key:
            provided = request.headers.get("X-API-Key", "")
            if not hmac.compare_digest(
                provided.encode("utf-8"), required_api_key.encode("utf-8")
            ):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "A valid X-API-Key header is required."},
                )
        content_length = request.headers.get("content-length")
        if content_length is not None:
            normalized_length = content_length.strip()
            if not normalized_length.isascii() or not normalized_length.isdigit():
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Content-Length must be a non-negative integer."},
                )
            if int(normalized_length) > max_request_bytes:
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": "Request body exceeds the configured size limit."
                    },
                )
        body = await request.body()
        if len(body) > max_request_bytes:
            return JSONResponse(
                status_code=413,
                content={
                    "detail": "Request body exceeds the configured size limit."
                },
            )
        return await call_next(request)

    @app.get("/", include_in_schema=False)
    def demo_page() -> FileResponse:
        return FileResponse(
            DEMO_PAGE,
            headers={
                "Content-Security-Policy": (
                    "default-src 'none'; style-src 'unsafe-inline'; "
                    "script-src 'unsafe-inline'; connect-src 'self'; "
                    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
                )
            },
        )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/triage", response_model=TriageResponse)
    def triage(ticket: TicketRequest, request: Request) -> dict[str, Any]:
        started = time.perf_counter()
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        # Alert first: a slow or failing model must not delay on-call.
        alert_status = request.app.state.alerter.alert_if_needed(
            ticket.id, ticket.subject, ticket.body
        )
        try:
            with _pipeline_ticket(ticket) as data:
                result = request.app.state.triage_pipeline.triage(data)
        except ValueError as error:
            raise HTTPException(
                status_code=502,
                detail=f"Triage extraction failed: {error}",
            ) from error
        except RuntimeError as error:
            raise HTTPException(
                status_code=503,
                detail=f"Triage service unavailable: {error}",
            ) from error
        except PROVIDER_ERRORS as error:
            # Provider messages can include key fragments, so expose only the type.
            raise HTTPException(
                status_code=503,
                detail=f"Triage service unavailable: {type(error).__name__}",
            ) from error
        LOGGER.info(
            "triage_request",
            extra={
                "request_id": request_id,
                "model": getattr(request.app.state.triage_pipeline.extractor, "model", "injected"),
                "tokens_in": result.prompt_tokens,
                "tokens_out": result.completion_tokens,
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "outcome": (
                    "escalated_without_extraction" if result.extraction_error else "ok"
                ),
                "error_type": result.extraction_error,
                **ticket_metadata(ticket.model_dump()),
            },
        )
        return {**result.as_dict(), "alert_status": alert_status}

    @app.post("/answer", response_model=AnswerResponse)
    def answer(ticket: TicketRequest, request: Request) -> dict[str, Any]:
        alert_status = request.app.state.alerter.alert_if_needed(
            ticket.id, ticket.subject, ticket.body
        )
        try:
            with _pipeline_ticket(ticket) as data:
                result: TriageAnswerResult = triage_and_answer(
                    data,
                    triage_pipeline=request.app.state.triage_pipeline,
                    retriever=request.app.state.retriever,
                    answerer=request.app.state.answerer,
                )
        except ValueError as error:
            raise HTTPException(
                status_code=502,
                detail=f"Answer generation failed: {error}",
            ) from error
        except RuntimeError as error:
            raise HTTPException(
                status_code=503,
                detail=f"Answer service unavailable: {error}",
            ) from error
        except PROVIDER_ERRORS as error:
            # Provider messages can include key fragments, so expose only the type.
            raise HTTPException(
                status_code=503,
                detail=f"Answer service unavailable: {type(error).__name__}",
            ) from error
        return {**result.as_dict(), "alert_status": alert_status}

    return app


app = create_app()
