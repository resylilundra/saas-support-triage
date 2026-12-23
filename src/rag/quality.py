"""Automatic quality control: review each draft, rewrite once, then use a person."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import Any, Mapping, Sequence

from openai import OpenAIError

from .. import config
from ..reliability import default_extractor
from .answer import AnswerGenerator, AnswerResult, DraftReview
from .judge import JUDGE_SYSTEM_PROMPT, GroundednessJudge
from .retrieve import RetrievedChunk


LOGGER = logging.getLogger(__name__)
# A reviewer that fails must not approve a draft, nor discard the triage result.
REVIEW_ERRORS = (ValueError, OpenAIError, TimeoutError, ConnectionError)


def default_reviewer() -> GroundednessJudge:
    """Review with a different model from the one that writes the drafts."""
    return GroundednessJudge(
        default_extractor(
            system_prompt=JUDGE_SYSTEM_PROMPT, models=(config.REVIEW_MODEL,)
        )
    )


class QualityControlledAnswerer:
    """Release a draft only after an independent model has approved it."""

    def __init__(
        self,
        generator: AnswerGenerator | None = None,
        reviewer: GroundednessJudge | None = None,
        *,
        max_rewrites: int = config.ANSWER_MAX_REWRITES,
    ) -> None:
        if max_rewrites < 0:
            raise ValueError("max_rewrites must be non-negative.")
        self.generator = generator or AnswerGenerator()
        self.reviewer = reviewer or default_reviewer()
        self.max_rewrites = max_rewrites

    def generate(
        self,
        ticket: Mapping[str, Any],
        retrieved_chunks: Sequence[RetrievedChunk],
    ) -> AnswerResult:
        """Return an approved draft, or no draft and the reason a person is needed."""
        review: DraftReview | None = None
        prompt_tokens = 0
        completion_tokens = 0
        for attempt in range(self.max_rewrites + 1):
            answer = self.generator.generate(ticket, retrieved_chunks, review=review)
            prompt_tokens += answer.prompt_tokens
            completion_tokens += answer.completion_tokens
            answer = replace(
                answer,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                rewrites=attempt,
            )
            if not answer.draft.strip():
                return replace(
                    answer, quality_check="no_draft", quality_reason=review and review.reason
                )
            try:
                verdict = self.reviewer.judge(
                    ticket,
                    {
                        "draft": answer.draft,
                        "cited_article_ids": answer.cited_article_ids,
                        "insufficient_context": answer.insufficient_context,
                    },
                    retrieved_chunks,
                )
            except REVIEW_ERRORS as error:
                # Provider messages can include key fragments, so log only the type.
                LOGGER.warning("Draft review unavailable: %s", type(error).__name__)
                return self._withhold(answer, "unavailable", "The draft could not be reviewed.")
            prompt_tokens += verdict.prompt_tokens
            completion_tokens += verdict.completion_tokens
            answer = replace(
                answer, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
            )
            if verdict.groundedness == "grounded" and verdict.answers_question:
                return replace(answer, quality_check="passed", quality_reason=verdict.reason)
            review = DraftReview(answer.draft, verdict.reason)

        assert review is not None
        LOGGER.warning("Draft rejected after %d rewrites.", self.max_rewrites)
        return self._withhold(answer, "failed", review.reason)

    @staticmethod
    def _withhold(answer: AnswerResult, status: str, reason: str) -> AnswerResult:
        return replace(
            answer,
            draft="",
            cited_article_ids=[],
            quality_check=status,
            quality_reason=reason,
        )
