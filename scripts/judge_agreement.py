"""Compare groundedness-judge labels with the human-labeling CSV."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
from typing import Sequence

from src.evaluate import wilson_interval


def agreement_metrics(human: Sequence[str], predicted: Sequence[str]) -> dict[str, float | int]:
    """Return accuracy and unweighted Cohen's kappa for paired labels."""
    if len(human) != len(predicted):
        raise ValueError("Human and judge label counts must match.")
    if not human:
        raise ValueError("At least one labeled pair is required.")
    total = len(human)
    observed = sum(first == second for first, second in zip(human, predicted, strict=True))
    labels = set(human) | set(predicted)
    human_counts = Counter(human)
    predicted_counts = Counter(predicted)
    expected = sum(
        human_counts[label] * predicted_counts[label] for label in labels
    ) / (total * total)
    accuracy = observed / total
    kappa = (
        (accuracy - expected) / (1 - expected)
        if expected < 1
        else (1.0 if accuracy == 1 else 0.0)
    )
    return {
        "n": total,
        "correct": observed,
        "accuracy": round(accuracy, 4),
        "cohen_kappa": round(kappa, 4),
    }


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data") / "judge_sample.csv",
    )
    args = parser.parse_args(argv)
    with args.input.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    pairs = [
        (row["human_label"].strip(), row["judge_prediction"].strip())
        for row in rows
        if row.get("human_label", "").strip()
        and row.get("judge_prediction", "").strip()
    ]
    if not pairs:
        parser.error(
            "No paired human_label and judge_prediction values found in the CSV."
        )
    human, predicted = zip(*pairs, strict=True)
    report = agreement_metrics(human, predicted)
    point, lower, upper = wilson_interval(report["correct"], report["n"])
    print(
        f"n={report['n']} accuracy={report['accuracy']:.4f} "
        f"Wilson95=[{lower:.4f}, {upper:.4f}] "
        f"Cohen's kappa={report['cohen_kappa']:.4f}"
    )


if __name__ == "__main__":
    main()
