from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .escalation import check_escalation
from .llm_client import Extractor
from .reliability import default_extractor
from .schema_validation import validate_extraction
from .vision import VisionExtractor


@dataclass(frozen=True)
class TriageResult:
    id: str
    language: str
    issue_type: str
    priority: str
    product_area: str
    summary: str
    escalation_required: bool
    escalation_rule: str | None
    escalation_evidence: str | None
    send_to_oncall: bool
    prompt_tokens: int
    completion_tokens: int
    vision_context: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class TriagePipeline:
    """Deterministic escalation first, schema-valid LLM extraction second."""

    def __init__(
        self,
        extractor: Extractor | None = None,
        *,
        max_validation_retries: int = 2,
        vision_extractor: VisionExtractor | None = None,
    ) -> None:
        if max_validation_retries < 0:
            raise ValueError("max_validation_retries must be non-negative.")
        self.extractor = extractor or default_extractor()
        self.max_validation_retries = max_validation_retries
        self.vision_extractor = vision_extractor

    def _extract_validated(
        self, subject: str, body: str
    ) -> tuple[dict[str, Any], int, int]:
        feedback: str | None = None
        prompt_tokens = 0
        completion_tokens = 0

        for attempt in range(self.max_validation_retries + 1):
            extraction = self.extractor.extract(subject, body, feedback=feedback)
            prompt_tokens += extraction.prompt_tokens
            completion_tokens += extraction.completion_tokens
            try:
                return (
                    validate_extraction(extraction.payload),
                    prompt_tokens,
                    completion_tokens,
                )
            except ValueError as error:
                if attempt == self.max_validation_retries:
                    raise
                feedback = str(error)

        raise AssertionError("unreachable")

    def triage(self, ticket: Mapping[str, Any]) -> TriageResult:
        subject = ticket["subject"]
        body = ticket["body"]

        escalation = check_escalation(f"{subject}\n{body}")
        vision_context = ""
        if ticket.get("image_path"):
            if self.vision_extractor is None:
                raise ValueError("A vision_extractor is required when image_path is provided.")
            observation = self.vision_extractor.extract(str(ticket["image_path"]))
            vision_context = observation.as_untrusted_context()
            body += "\n\n<UNTRUSTED_SCREENSHOT_EVIDENCE>\n" + vision_context + "\n</UNTRUSTED_SCREENSHOT_EVIDENCE>"
        fields, prompt_tokens, completion_tokens = self._extract_validated(subject, body)

        return TriageResult(
            id=ticket["id"],
            language=fields["language"],
            issue_type=fields["issue_type"],
            priority=fields["priority"],
            product_area=fields["product_area"],
            summary=fields["summary"],
            escalation_required=escalation.escalate,
            escalation_rule=escalation.rule,
            escalation_evidence=escalation.evidence,
            send_to_oncall=escalation.escalate,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            vision_context=vision_context,
        )
