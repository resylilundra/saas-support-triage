from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from . import config
from .batch import run_batch
from .llm_client import DEFAULT_MODEL, SYSTEM_PROMPT, LLMExtractor
from .triage import TriagePipeline


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TICKETS_PATH = PROJECT_ROOT / "data" / "tickets.jsonl"
LABELS_PATH = PROJECT_ROOT / "data" / "gold_labels.jsonl"
HOLDOUT_TICKETS_PATH = PROJECT_ROOT / "data" / "holdout_tickets.jsonl"
HOLDOUT_LABELS_PATH = PROJECT_ROOT / "data" / "holdout_labels.jsonl"
TRAIN_TICKETS_PATH = PROJECT_ROOT / "data" / "train_tickets.jsonl"
TRAIN_LABELS_PATH = PROJECT_ROOT / "data" / "train_labels.jsonl"
TEST_TICKETS_PATH = PROJECT_ROOT / "data" / "test_tickets.jsonl"
TEST_LABELS_PATH = PROJECT_ROOT / "data" / "test_labels.jsonl"
SPLITS = {
    "dev": (TICKETS_PATH, LABELS_PATH),
    "holdout": (HOLDOUT_TICKETS_PATH, HOLDOUT_LABELS_PATH),
    "train": (TRAIN_TICKETS_PATH, TRAIN_LABELS_PATH),
    "test": (TEST_TICKETS_PATH, TEST_LABELS_PATH),
}

INPUT_USD_PER_1M_TOKENS = config.CHAT_INPUT_USD_PER_1M_TOKENS
OUTPUT_USD_PER_1M_TOKENS = config.CHAT_OUTPUT_USD_PER_1M_TOKENS
# Generous allowance for the five-field JSON response (about 50 tokens in practice).
COMPLETION_TOKENS_PER_CALL = 500

FIELDS_TO_SCORE = {
    "language": "language",
    "issue_type": "issue_type",
    "priority": "priority",
    "product_area": "product_area",
    "escalation_required": "escalation_required",
}


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Return point estimate and a two-sided Wilson 95% interval."""
    if n <= 0:
        raise ValueError("n must be positive.")
    if k < 0 or k > n:
        raise ValueError("k must be between 0 and n.")

    point = k / n
    z_squared = z * z
    denominator = 1 + z_squared / n
    center = (point + z_squared / (2 * n)) / denominator
    margin = z * math.sqrt(
        (point * (1 - point) / n) + (z_squared / (4 * n * n))
    ) / denominator
    return (
        round(point, 4),
        round(max(0.0, center - margin), 4),
        round(min(1.0, center + margin), 4),
    )


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def get_paths(split: str) -> tuple[Path, Path]:
    try:
        return SPLITS[split]
    except KeyError as error:
        raise ValueError(f"Unknown split {split!r}; choose from {sorted(SPLITS)}") from error


def _percentile_50(values: Sequence[float]) -> float:
    ordered = sorted(values)
    return statistics.median(ordered)


def estimated_max_cost(
    tickets: Sequence[dict[str, Any]], *, max_validation_retries: int = 2
) -> float:
    """Bound a live run before any API request, counting UTF-8 bytes as tokens.

    Every call resends the system prompt, which is far longer than a ticket.
    """
    prompt_tokens = sum(
        len((SYSTEM_PROMPT + ticket["subject"] + ticket["body"]).encode("utf-8"))
        for ticket in tickets
    )
    completion_tokens = len(tickets) * COMPLETION_TOKENS_PER_CALL
    return (1 + max_validation_retries) * (
        prompt_tokens * config.CHAT_INPUT_USD_PER_1M_TOKENS
        + completion_tokens * config.CHAT_OUTPUT_USD_PER_1M_TOKENS
    ) / 1_000_000


def run(
    pipeline: TriagePipeline,
    tickets: Sequence[dict[str, Any]],
    labels: Sequence[dict[str, Any]],
    *,
    split: str = "dev",
    input_usd_per_1m_tokens: float = INPUT_USD_PER_1M_TOKENS,
    output_usd_per_1m_tokens: float = OUTPUT_USD_PER_1M_TOKENS,
    concurrency: int = 1,
) -> dict[str, Any]:
    """Score a pipeline against gold labels and return a JSON-serializable report."""
    labels_by_id = {label["id"]: label for label in labels}
    ticket_ids = [ticket["id"] for ticket in tickets]

    if len(ticket_ids) != len(set(ticket_ids)):
        raise ValueError("Ticket IDs must be unique.")
    if not set(ticket_ids).issubset(labels_by_id):
        raise ValueError("Some ticket IDs have no gold label.")

    correct: dict[str, int] = {field: 0 for field in FIELDS_TO_SCORE}
    mismatches: dict[str, list[dict[str, Any]]] = {
        field: [] for field in FIELDS_TO_SCORE
    }
    latencies_ms: list[float] = []
    input_tokens = 0
    output_tokens = 0

    def triage_one(ticket: dict[str, Any]) -> tuple[Any, float]:
        started_at = time.perf_counter()
        result = pipeline.triage(ticket)
        latency = (time.perf_counter() - started_at) * 1000
        if result.extraction_error is not None:
            raise RuntimeError(
                f"Extraction failed for {ticket['id']} ({result.extraction_error}); "
                "refusing to score missing fields as model answers."
            )
        return result, latency

    if concurrency > 1:
        async def worker(ticket: dict[str, Any]) -> tuple[Any, float]:
            return await asyncio.to_thread(triage_one, ticket)

        batch = asyncio.run(run_batch(tickets, worker, concurrency=concurrency))
        failures = [item.error for item in batch if item.error]
        if failures:
            raise RuntimeError(f"{len(failures)} ticket(s) failed; first error: {failures[0]}")
        completed = [item.value for item in batch]
    else:
        completed = [triage_one(ticket) for ticket in tickets]

    for ticket, completed_item in zip(tickets, completed, strict=True):
        assert completed_item is not None
        result, latency = completed_item
        latencies_ms.append(latency)

        label = labels_by_id[ticket["id"]]
        prediction = result.as_dict()

        for prediction_field, label_field in FIELDS_TO_SCORE.items():
            if prediction[prediction_field] == label[label_field]:
                correct[prediction_field] += 1
            else:
                mismatches[prediction_field].append(
                    {
                        "id": ticket["id"],
                        "predicted": prediction[prediction_field],
                        "expected": label[label_field],
                    }
                )

        input_tokens += result.prompt_tokens
        output_tokens += result.completion_tokens

    total = len(tickets)
    accuracy = {
        field: {
            "correct": correct[field],
            "total": total,
            "accuracy_pct": round(correct[field] / total * 100, 1),
            "wilson_95": {
                "point": wilson_interval(correct[field], total)[0],
                "lower": wilson_interval(correct[field], total)[1],
                "upper": wilson_interval(correct[field], total)[2],
            },
            "mismatches": mismatches[field],
        }
        for field in FIELDS_TO_SCORE
    }

    estimated_cost_usd = (
        input_tokens * input_usd_per_1m_tokens
        + output_tokens * output_usd_per_1m_tokens
    ) / 1_000_000

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "split": split,
        "model": getattr(pipeline.extractor, "model", "injected extractor"),
        "evaluated": total,
        "accuracy": accuracy,
        "latency_ms": {
            "mean": round(statistics.fmean(latencies_ms), 1),
            "p50": round(_percentile_50(latencies_ms), 1),
            "max": round(max(latencies_ms), 1),
        },
        "tokens": {
            "input": input_tokens,
            "output": output_tokens,
            "input_usd_per_1m": input_usd_per_1m_tokens,
            "output_usd_per_1m": output_usd_per_1m_tokens,
            "estimated_cost_usd": round(estimated_cost_usd, 6),
        },
        "summary_scored": False,
    }


def print_report(report: dict[str, Any]) -> None:
    print(f"\nSplit: {report['split']}")
    print(f"Model: {report['model']}")
    print(f"Tickets evaluated: {report['evaluated']}")
    print("\nAccuracy:")
    for field, scores in report["accuracy"].items():
        interval = scores["wilson_95"]
        print(
            f"  {field}: {scores['correct']}/{scores['total']} "
            f"({scores['accuracy_pct']:.1f}%, "
            f"95% CI [{interval['lower']:.4f}, {interval['upper']:.4f}])"
        )
        for mismatch in scores["mismatches"]:
            print(
                f"    {mismatch['id']}: {mismatch['predicted']!r} "
                f"!= {mismatch['expected']!r}"
            )

    latency = report["latency_ms"]
    tokens = report["tokens"]
    print(
        f"\nLatency (ms): mean {latency['mean']}, p50 {latency['p50']}, "
        f"max {latency['max']}"
    )
    print(f"Input tokens: {tokens['input']}")
    print(f"Output tokens: {tokens['output']}")
    print(f"Estimated API cost: ${tokens['estimated_cost_usd']:.6f}")
    print("Summary accuracy: not scored (gold labels contain no summaries).")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split",
        choices=sorted(SPLITS),
        default="dev",
        help="dev is the 40-ticket tuning set; holdout is 16 unseen tickets.",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--concurrency", type=int, default=config.BATCH_CONCURRENCY)
    parser.add_argument("--max-cost-usd", type=float, default=1.0)
    parser.add_argument(
        "--output",
        type=Path,
        help="Defaults to reports/<split>_report.json.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Evaluate only the first N tickets (useful for a quick smoke test).",
    )
    args = parser.parse_args(argv)

    tickets_path, labels_path = get_paths(args.split)
    tickets = load_jsonl(tickets_path)
    labels = load_jsonl(labels_path)
    if args.limit is not None:
        if args.limit < 1:
            parser.error("--limit must be at least 1")
        tickets = tickets[: args.limit]

    if args.concurrency < 1:
        parser.error("--concurrency must be at least 1")
    if args.max_cost_usd < 0:
        parser.error("--max-cost-usd must be non-negative")
    maximum = estimated_max_cost(tickets)
    if maximum > args.max_cost_usd:
        parser.error(
            f"Estimated maximum cost ${maximum:.6f} exceeds --max-cost-usd "
            f"${args.max_cost_usd:.6f}; no API call was made."
        )

    pipeline = TriagePipeline(LLMExtractor(model=args.model))
    report = run(pipeline, tickets, labels, split=args.split, concurrency=args.concurrency)
    print_report(report)

    output = args.output or PROJECT_ROOT / "reports" / f"{args.split}_report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"\nReport written to {output}")


if __name__ == "__main__":
    main()
