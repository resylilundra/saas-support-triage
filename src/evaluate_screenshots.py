"""Evaluate a vision extractor on the synthetic screenshot corpus."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .vision import FakeVisionExtractor, OpenAIVisionExtractor, VisionExtractor, VisionObservation


def evaluate(extractor: VisionExtractor, rows: list[dict[str, object]], root: Path) -> dict[str, int]:
    """Return exact visible-text matches for a fixed synthetic corpus."""
    matched = sum(
        extractor.extract(root / str(row["image_path"])).visible_error_text == row["visible_error_text"]
        for row in rows
    )
    return {"matched": matched, "total": len(rows)}


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("fake", "openai"), default="fake")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    rows = [json.loads(line) for line in (root / "data" / "screenshot_gold.jsonl").read_text(encoding="utf-8").splitlines()]
    observations = {
        Path(str(row["image_path"])).name: VisionObservation(
            str(row["visible_error_text"]), str(row["ui_area"]), bool(row["readable"])
        )
        for row in rows
    }
    extractor = FakeVisionExtractor(observations) if args.provider == "fake" else OpenAIVisionExtractor()
    result = evaluate(extractor, rows, root)
    print(f"Screenshot text extraction: {result['matched']}/{result['total']}")


if __name__ == "__main__":
    main()
