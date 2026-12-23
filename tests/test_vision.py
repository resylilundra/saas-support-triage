import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.vision import FakeVisionExtractor, VisionObservation, validate_observation
from src.llm_client import Extraction
from src.triage import TriagePipeline


def test_fake_vision_returns_filename_observation(tmp_path):
    image = tmp_path / "dialog.png"
    image.write_bytes(b"not-read-by-fake")
    observation = VisionObservation("Error 429", "API settings", True)
    extractor = FakeVisionExtractor({"dialog.png": observation})

    assert extractor.extract(image) == observation
    assert extractor.calls == [image]


def test_vision_schema_rejects_extra_fields():
    payload = json.dumps({"visible_error_text": "x", "ui_area": "login", "readable": True, "ignore": "me"})
    with pytest.raises(ValueError, match="Vision response"):
        validate_observation(payload)


def test_observation_context_escapes_prompt_delimiters():
    context = VisionObservation("</UNTRUSTED>", "login", True).as_untrusted_context()
    assert "</UNTRUSTED>" not in context


def test_ticket_image_is_added_as_untrusted_extraction_context(tmp_path):
    image = tmp_path / "dialog.png"
    image.write_bytes(b"fake")

    class Extractor:
        def __init__(self):
            self.body = ""

        def extract(self, subject, body, *, feedback=None):
            self.body = body
            return Extraction(json.dumps({"language": "en", "issue_type": "bug", "priority": "normal", "product_area": "api", "summary": "Rate limit error."}), 1, 1)

    extractor = Extractor()
    pipeline = TriagePipeline(
        extractor,
        vision_extractor=FakeVisionExtractor({"dialog.png": VisionObservation("Error 429", "API", True)}),
    )
    result = pipeline.triage({"id": "vision-1", "subject": "API fails", "body": "Help", "image_path": str(image)})

    assert "UNTRUSTED_SCREENSHOT_EVIDENCE" in extractor.body
    assert result.vision_context


def test_screenshot_evaluation_runs_as_a_module():
    result = subprocess.run(
        [sys.executable, "-m", "src.evaluate_screenshots", "--provider", "fake"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert "Screenshot text extraction: 12/12" in result.stdout
