"""FastAPI endpoints for deterministic triage and grounded answers."""

from __future__ import annotations

import hmac
import logging
import time
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from src import config
from src.escalation import EscalationResult, check_escalation
from src.factories import make_embedder, make_vector_store
from src.rag.answer import AnswerGenerator, TriageAnswerResult, triage_and_answer
from src.rag.retrieve import Retriever
from src.triage import TriagePipeline
from src.structured_logging import configure_json_logging, ticket_metadata


LOGGER = logging.getLogger(__name__)
configure_json_logging(LOGGER)


class TicketRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=128)
    subject: str = Field(min_length=1, max_length=1000)
    body: str = Field(max_length=12000)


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


def _routing_only_response(ticket_id: str, route: EscalationResult) -> dict[str, Any]:
    """Preserve deterministic on-call routing when LLM extraction is unavailable."""
    return {
        "id": ticket_id,
        "language": None,
        "issue_type": None,
        "priority": None,
        "product_area": None,
        "summary": None,
        "escalation_required": True,
        "escalation_rule": route.rule,
        "escalation_evidence": route.evidence,
        "send_to_oncall": True,
        "prompt_tokens": 0,
        "completion_tokens": 0,
    }


def _default_dependencies() -> tuple[TriagePipeline, Retriever, AnswerGenerator]:
    triage_pipeline = TriagePipeline()
    embedder = make_embedder()
    store = make_vector_store(embedder)
    return triage_pipeline, Retriever(embedder, store), AnswerGenerator()


def create_app(
    *,
    triage_pipeline: TriagePipeline | None = None,
    retriever: Retriever | None = None,
    answerer: AnswerGenerator | None = None,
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
    required_api_key = config.API_KEY if api_key is None else api_key

    @app.middleware("http")
    async def enforce_request_controls(request: Request, call_next: Any) -> Any:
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
        if request.url.path != "/health" and required_api_key:
            provided = request.headers.get("X-API-Key", "")
            if not hmac.compare_digest(
                provided.encode("utf-8"), required_api_key.encode("utf-8")
            ):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "A valid X-API-Key header is required."},
                )
        return await call_next(request)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/triage", response_model=TriageResponse)
    def triage(ticket: TicketRequest, request: Request) -> dict[str, Any]:
        started = time.perf_counter()
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        route = check_escalation(f"{ticket.subject}\n{ticket.body}")
        try:
            result = request.app.state.triage_pipeline.triage(
                ticket.model_dump()
            )
        except Exception as error:
            # Provider SDK errors share no base class with ours, so catch broadly:
            # no extraction failure may hide an incident from on-call.
            if route.escalate:
                LOGGER.warning(
                    "triage_request",
                    extra={
                        "request_id": request_id,
                        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                        "outcome": "escalated_without_extraction",
                        "error_type": type(error).__name__,
                        **ticket_metadata(ticket.model_dump()),
                    },
                )
                return _routing_only_response(ticket.id, route)
            if isinstance(error, ValueError):
                raise HTTPException(
                    status_code=502,
                    detail=f"Triage extraction failed: {error}",
                ) from error
            if isinstance(error, RuntimeError):
                raise HTTPException(
                    status_code=503,
                    detail=f"Triage service unavailable: {error}",
                ) from error
            raise
        LOGGER.info(
            "triage_request",
            extra={
                "request_id": request_id,
                "model": getattr(request.app.state.triage_pipeline.extractor, "model", "injected"),
                "tokens_in": result.prompt_tokens,
                "tokens_out": result.completion_tokens,
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "outcome": "ok",
                **ticket_metadata(ticket.model_dump()),
            },
        )
        return result.as_dict()

    @app.post("/answer", response_model=AnswerResponse)
    def answer(ticket: TicketRequest, request: Request) -> dict[str, Any]:
        try:
            result: TriageAnswerResult = triage_and_answer(
                ticket.model_dump(),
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
        return result.as_dict()

    return app


app = create_app()
