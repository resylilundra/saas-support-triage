"""Evaluate KB retrieval quality using synthetic development or frozen holdout data."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import config
from .evaluate import load_jsonl, wilson_interval
from .rag.answer import AnswerGenerator
from .rag.chunk import Chunk, chunk_fixed_size
from .rag.embed import Embedder, FakeEmbedder, LocalMultilingualEmbedder, OpenAIEmbedder
from .rag.judge import GroundednessJudge
from .rag.retrieve import RetrievedChunk, Retriever
from .rag.store import QdrantVectorStore


DATA = config.PROJECT_ROOT / "data"
REPORTS = config.PROJECT_ROOT / "reports"
SPLITS = {
    "dev": DATA / "kb_eval_dev.jsonl",
    "holdout": DATA / "kb_eval_holdout.jsonl",
}
ARTICLE_PATHS = DATA / "kb"
JUDGE_SAMPLE_PATH = DATA / "judge_sample.csv"
K_VALUES = (1, 3, 5)
DEFAULT_MODELS = ("fake", "openai-small", "openai-large", "local")


def percentile(values: Sequence[float], percentile_value: float) -> float:
    """Return a linearly interpolated percentile for a non-empty sequence."""
    if not values:
        raise ValueError("Cannot calculate a percentile from no values.")
    if not 0 <= percentile_value <= 100:
        raise ValueError("Percentile must be between 0 and 100.")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * percentile_value / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _metric_group(
    queries: Sequence[Mapping[str, Any]],
    retrieved_by_id: Mapping[str, Sequence[str]],
    *,
    mode: str,
    k_values: Sequence[int],
) -> dict[str, Any]:
    hit_counts = {k: 0 for k in k_values}
    relevant_count = 0
    reciprocal_rank_sum = 0.0
    query_count = 0
    for query in queries:
        ranked = list(retrieved_by_id.get(query["id"], ()))
        all_relevant = set(query["relevant_article_ids"])
        if mode == "same":
            relevant = {query["same_language_article_id"]}
        elif mode == "cross":
            relevant = all_relevant - {query["same_language_article_id"]}
        else:
            relevant = all_relevant
        if not relevant:
            continue
        relevant_count += len(relevant)
        query_count += 1
        reciprocal_rank_sum += next(
            (1 / rank for rank, article_id in enumerate(ranked, 1) if article_id in relevant),
            0.0,
        )
        for k in k_values:
            hit_counts[k] += len(set(ranked[:k]) & relevant)

    recalls = {}
    for k in k_values:
        hits = hit_counts[k]
        point, lower, upper = wilson_interval(hits, relevant_count)
        recalls[str(k)] = {
            "hits": hits,
            "total": relevant_count,
            "value": round(hits / relevant_count, 4),
            "wilson_95": {
                "point": point,
                "lower": lower,
                "upper": upper,
            },
        }
    return {
        "n_queries": query_count,
        "recall_at_k": recalls,
        "mrr": round(reciprocal_rank_sum / query_count, 4),
    }


def compute_retrieval_metrics(
    queries: Sequence[Mapping[str, Any]],
    retrieved_by_id: Mapping[str, Sequence[str]],
    *,
    k_values: Sequence[int] = K_VALUES,
) -> dict[str, Any]:
    """Calculate overall, per-language, same-language, and cross-language scores."""
    if not queries:
        raise ValueError("At least one query is required.")
    if not k_values or any(k < 1 for k in k_values):
        raise ValueError("k_values must contain positive integers.")
    languages = sorted({query["language"] for query in queries})
    return {
        "overall": _metric_group(
            queries, retrieved_by_id, mode="all", k_values=k_values
        ),
        "per_language": {
            language: _metric_group(
                [query for query in queries if query["language"] == language],
                retrieved_by_id,
                mode="all",
                k_values=k_values,
            )
            for language in languages
        },
        "same_language": _metric_group(
            queries, retrieved_by_id, mode="same", k_values=k_values
        ),
        "cross_language": _metric_group(
            queries, retrieved_by_id, mode="cross", k_values=k_values
        ),
    }


def citation_validity_rate(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Measure whether every cited ID appears in that answer's retrieved context."""
    if not records:
        return {"status": "not_run", "reason": "No generated answers were evaluated."}
    valid = sum(
        set(record["cited_article_ids"]).issubset(record["retrieved_article_ids"])
        for record in records
    )
    point, lower, upper = wilson_interval(valid, len(records))
    return {
        "valid": valid,
        "total": len(records),
        "rate": round(valid / len(records), 4),
        "wilson_95": {"point": point, "lower": lower, "upper": upper},
    }


def use_holdout_once(marker: Path, *, allow_rerun: bool) -> None:
    """Mark a frozen holdout as accessed and require explicit repeat consent."""
    if marker.exists():
        if not allow_rerun:
            raise RuntimeError(
                "The RAG holdout has already been run. Pass --allow-rerun to "
                "continue; this will burn the split."
            )
        print(
            "WARNING: rerunning the RAG holdout; this split is now considered burned."
        )
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(
        f"holdout accessed at {datetime.now(timezone.utc).isoformat()}\n",
        encoding="utf-8",
    )


def load_articles() -> list[dict[str, Any]]:
    """Load KB articles in stable filename order."""
    paths = sorted(ARTICLE_PATHS.glob("kb-*.json"))
    if not paths:
        raise FileNotFoundError("No KB article files found in data/kb.")
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]


def write_judge_sample(path: Path = JUDGE_SAMPLE_PATH) -> None:
    """Create a 20-query human-labeling sample without replacing existing labels."""
    if path.exists():
        return
    queries = load_jsonl(SPLITS["dev"])[:20]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=(
                "id",
                "ticket_text",
                "language",
                "relevant_article_ids",
                "human_label",
                "judge_prediction",
            ),
        )
        writer.writeheader()
        for query in queries:
            writer.writerow(
                {
                    "id": query["id"],
                    "ticket_text": query["ticket_text"],
                    "language": query["language"],
                    "relevant_article_ids": json.dumps(
                        query["relevant_article_ids"], ensure_ascii=False
                    ),
                    "human_label": "",
                    "judge_prediction": "",
                }
            )


def update_judge_sample(path: Path, predictions: Mapping[str, str]) -> None:
    """Write judge outputs by ID while preserving any human labels."""
    if not path.exists():
        return
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        if fieldnames is None or "judge_prediction" not in fieldnames:
            raise ValueError("Judge sample is missing the judge_prediction column.")
        rows = list(reader)
    for row in rows:
        if row["id"] in predictions:
            row["judge_prediction"] = predictions[row["id"]]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _chunks(articles: Sequence[Mapping[str, Any]], size: int) -> list[Chunk]:
    overlap = min(config.CHUNK_OVERLAP, size - 1)
    return [
        chunk
        for article in articles
        for chunk in chunk_fixed_size(article, size=size, overlap=overlap)
    ]


def _make_embedder(model: str) -> Embedder:
    if model == "fake":
        return FakeEmbedder()
    if model == "openai-small":
        return OpenAIEmbedder()
    if model == "openai-large":
        return OpenAIEmbedder(
            model=config.LARGE_EMBEDDING_MODEL,
            vector_size=config.LARGE_EMBEDDING_VECTOR_SIZE,
            usd_per_1m_tokens=config.OPENAI_LARGE_EMBEDDING_PRICE_USD_PER_1M_TOKENS,
        )
    if model == "local":
        return LocalMultilingualEmbedder()
    raise ValueError(f"Unknown embedding model option {model!r}.")


def _available_models(requested: Sequence[str]) -> tuple[list[str], dict[str, str]]:
    available = []
    skipped = {}
    for model in requested:
        if model in {"openai-small", "openai-large"} and not os.getenv(
            "OPENAI_API_KEY"
        ):
            skipped[model] = "OPENAI_API_KEY is not set."
        elif model == "local" and importlib.util.find_spec("sentence_transformers") is None:
            skipped[model] = (
                "Optional sentence-transformers package is not installed."
            )
        else:
            available.append(model)
    return available, skipped


def _embedding_price(model: str) -> float:
    if model == "openai-small":
        return config.OPENAI_EMBEDDING_PRICE_USD_PER_1M_TOKENS
    if model == "openai-large":
        return config.OPENAI_LARGE_EMBEDDING_PRICE_USD_PER_1M_TOKENS
    return 0.0


def _preflight_cost(
    articles: Sequence[Mapping[str, Any]],
    queries: Sequence[Mapping[str, Any]],
    chunk_sizes: Sequence[int],
    models: Sequence[str],
    *,
    include_answers: bool,
) -> float:
    estimate = 0.0
    query_bytes = sum(len(str(query["ticket_text"]).encode("utf-8")) for query in queries)
    for size in chunk_sizes:
        chunk_bytes = sum(
            len(chunk.text.encode("utf-8")) for chunk in _chunks(articles, size)
        )
        for model in models:
            estimate += (chunk_bytes + query_bytes) * _embedding_price(model) / 1_000_000
    if include_answers:
        ticket_bytes = sum(
            len(str(query["ticket_text"]).encode("utf-8")) for query in queries[:20]
        )
        article_bytes = sum(
            len(str(article["body"]).encode("utf-8")) for article in articles
        )
        prompt_upper = 20 * (ticket_bytes + 2 * article_bytes + 10_000)
        answer_output_upper = 20 * 300
        judge_output_upper = 20 * 100
        estimate += (
            prompt_upper * 2 * config.CHAT_INPUT_USD_PER_1M_TOKENS
            + (answer_output_upper + judge_output_upper)
            * config.CHAT_OUTPUT_USD_PER_1M_TOKENS
        ) / 1_000_000
    return estimate


def evaluate_configuration(
    articles: Sequence[Mapping[str, Any]],
    queries: Sequence[Mapping[str, Any]],
    embedder: Embedder,
    *,
    chunk_size: int,
    top_k: int = 5,
) -> tuple[dict[str, Any], dict[str, list[RetrievedChunk]]]:
    """Index and score one chunk-size/embedder configuration."""
    chunks = _chunks(articles, chunk_size)
    store = QdrantVectorStore(
        vector_size=embedder.vector_size,
        location=":memory:",
        collection_name=f"rag_{chunk_size}",
    )
    try:
        retriever = Retriever(embedder, store)
        index_tokens, index_cost = retriever.index(chunks)
        retrieved_by_id: dict[str, list[str]] = {}
        retrieved_chunks: dict[str, list[RetrievedChunk]] = {}
        latencies = []
        query_tokens = 0
        query_cost = 0.0
        for query in queries:
            started = time.perf_counter()
            result = retriever.retrieve(
                query["ticket_text"],
                top_k=top_k,
                language=None,
            )
            latencies.append((time.perf_counter() - started) * 1000)
            retrieved_by_id[query["id"]] = [
                chunk.article_id for chunk in result.chunks
            ]
            retrieved_chunks[query["id"]] = result.chunks
            query_tokens += result.embedding_tokens
            query_cost += result.embedding_cost_usd
        report = {
            "chunk_size": chunk_size,
            "embedding_model": embedder.model_name,
            "metrics": compute_retrieval_metrics(queries, retrieved_by_id),
            "latency_ms": {
                "p50": round(percentile(latencies, 50), 2),
                "p95": round(percentile(latencies, 95), 2),
            },
            "embedding_tokens": index_tokens + query_tokens,
            "estimated_cost_usd": round(index_cost + query_cost, 8),
        }
        return report, retrieved_chunks
    finally:
        store.close()


def _run_answer_quality(
    queries: Sequence[Mapping[str, Any]],
    retrieved_by_id: Mapping[str, Sequence[RetrievedChunk]],
    *,
    run_judge: bool,
    judge_sample_path: Path,
) -> dict[str, Any]:
    answerer = AnswerGenerator()
    judge = GroundednessJudge() if run_judge else None
    citation_records = []
    judge_labels: dict[str, str] = {}
    judge_counts = {"grounded": 0, "partially": 0, "not": 0}
    prompt_tokens = 0
    completion_tokens = 0
    for query in queries[:20]:
        chunks = retrieved_by_id.get(query["id"], [])
        answer = answerer.generate(
            {"subject": query["ticket_text"], "body": ""},
            chunks,
        )
        retrieved_ids = [chunk.article_id for chunk in chunks]
        citation_records.append(
            {
                "cited_article_ids": answer.cited_article_ids,
                "retrieved_article_ids": retrieved_ids,
            }
        )
        prompt_tokens += answer.prompt_tokens
        completion_tokens += answer.completion_tokens
        if judge is not None:
            scored = judge.judge(
                {"subject": query["ticket_text"], "body": ""},
                {
                    "draft": answer.draft,
                    "cited_article_ids": answer.cited_article_ids,
                    "insufficient_context": answer.insufficient_context,
                },
                chunks,
            )
            judge_counts[scored.groundedness] += 1
            judge_labels[query["id"]] = scored.groundedness
            prompt_tokens += scored.prompt_tokens
            completion_tokens += scored.completion_tokens
    if run_judge:
        update_judge_sample(judge_sample_path, judge_labels)
    report: dict[str, Any] = {
        "citation_validity": citation_validity_rate(citation_records),
        "answers_evaluated": len(citation_records),
        "chat_tokens": {
            "input": prompt_tokens,
            "output": completion_tokens,
            "estimated_cost_usd": round(
                (
                    prompt_tokens * config.CHAT_INPUT_USD_PER_1M_TOKENS
                    + completion_tokens * config.CHAT_OUTPUT_USD_PER_1M_TOKENS
                )
                / 1_000_000,
                8,
            ),
        },
    }
    if run_judge:
        report["judge_groundedness_counts"] = judge_counts
    return report


def _print_report(report: Mapping[str, Any]) -> None:
    print(f"RAG retrieval evaluation: split={report['split']}")
    print(
        "Chunk size | Embedding model | Recall@1 | Recall@3 | Recall@5 | "
        "MRR | p50 ms | p95 ms | tokens | cost USD"
    )
    for result in report["configurations"]:
        overall = result["metrics"]["overall"]
        recalls = overall["recall_at_k"]
        recall_text = [
            f"{recalls[str(k)]['value']:.3f} "
            f"[{recalls[str(k)]['wilson_95']['lower']:.3f},"
            f"{recalls[str(k)]['wilson_95']['upper']:.3f}]"
            for k in K_VALUES
        ]
        print(
            f"{result['chunk_size']:>10} | {result['embedding_model']:<15} | "
            f"{recall_text[0]} | {recall_text[1]} | {recall_text[2]} | "
            f"{overall['mrr']:.3f} | {result['latency_ms']['p50']:.2f} | "
            f"{result['latency_ms']['p95']:.2f} | "
            f"{result['embedding_tokens']} | ${result['estimated_cost_usd']:.6f}"
        )
    citation = report["answer_quality"]["citation_validity"]
    if citation.get("status") == "not_run":
        print(f"Citation validity: not run ({citation['reason']})")
    else:
        interval = citation["wilson_95"]
        print(
            f"Citation validity: {citation['valid']}/{citation['total']} "
            f"({citation['rate']:.3f}, 95% CI [{interval['lower']:.3f}, "
            f"{interval['upper']:.3f}])"
        )
    if "judge_groundedness_counts" in report["answer_quality"]:
        print(
            "Judge groundedness counts: "
            + json.dumps(
                report["answer_quality"]["judge_groundedness_counts"],
                sort_keys=True,
            )
        )
    chat_tokens = report["answer_quality"].get("chat_tokens")
    if chat_tokens:
        print(
            f"Answer/judge tokens: input={chat_tokens['input']} "
            f"output={chat_tokens['output']}, "
            f"estimated cost=${chat_tokens['estimated_cost_usd']:.6f}"
        )
    if report["skipped_models"]:
        print("Skipped embedding options:")
        for model, reason in report["skipped_models"].items():
            print(f"  {model}: {reason}")


def run_evaluation(
    *,
    split: str,
    chunk_sizes: Sequence[int],
    embedding_models: Sequence[str],
    max_cost_usd: float,
    run_answers: bool = False,
    run_judge: bool = False,
    allow_rerun: bool = False,
    output: Path | None = None,
    judge_sample_path: Path = JUDGE_SAMPLE_PATH,
    reports_dir: Path = REPORTS,
) -> dict[str, Any]:
    """Run configured retrieval comparisons and optionally score answers."""
    if split not in SPLITS:
        raise ValueError(f"Unknown split {split!r}; choose from {sorted(SPLITS)}.")
    if max_cost_usd < 0:
        raise ValueError("--max-cost-usd must be non-negative.")
    if not chunk_sizes or any(size < 1 for size in chunk_sizes):
        raise ValueError("All chunk sizes must be positive.")
    if run_judge:
        run_answers = True
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("--judge requires OPENAI_API_KEY.")
    if run_answers and not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("--answers requires OPENAI_API_KEY.")
    if split == "holdout":
        use_holdout_once(reports_dir / ".holdout_ran", allow_rerun=allow_rerun)

    articles = load_articles()
    queries = load_jsonl(SPLITS[split])
    models, skipped = _available_models(embedding_models)
    if not models:
        raise RuntimeError("No requested embedding providers are available.")
    estimated_cost = _preflight_cost(
        articles,
        queries,
        chunk_sizes,
        models,
        include_answers=run_answers,
    )
    if estimated_cost > max_cost_usd:
        raise RuntimeError(
            f"Conservative maximum estimate ${estimated_cost:.6f} exceeds "
            f"--max-cost-usd ${max_cost_usd:.6f}; no paid call was made."
        )

    write_judge_sample(judge_sample_path)
    configurations = []
    primary_chunks: dict[str, list[RetrievedChunk]] = {}
    for size in chunk_sizes:
        for model in models:
            embedder = _make_embedder(model)
            config_report, retrieved = evaluate_configuration(
                articles, queries, embedder, chunk_size=size
            )
            configurations.append(config_report)
            if not primary_chunks:
                primary_chunks = retrieved

    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "split": split,
        "evaluated_queries": len(queries),
        "preflight_max_cost_usd": round(estimated_cost, 8),
        "configurations": configurations,
        "skipped_models": skipped,
        "answer_quality": (
            _run_answer_quality(
                queries,
                primary_chunks,
                run_judge=run_judge,
                judge_sample_path=judge_sample_path,
            )
            if run_answers
            else {
                "citation_validity": {
                    "status": "not_run",
                    "reason": "Pass --answers or --judge to evaluate generated answers.",
                }
            }
        ),
    }
    destination = output or reports_dir / f"rag_{split}_report.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    _print_report(report)
    print(f"\nReport written to {destination}")
    return report


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=sorted(SPLITS), default="dev")
    parser.add_argument("--chunk-sizes", nargs="+", type=int, default=[300, 600, 1200])
    parser.add_argument(
        "--embedding-models",
        nargs="+",
        choices=DEFAULT_MODELS,
        default=list(DEFAULT_MODELS),
    )
    parser.add_argument("--max-cost-usd", type=float, default=1.0)
    parser.add_argument("--answers", action="store_true")
    parser.add_argument("--judge", action="store_true")
    parser.add_argument("--allow-rerun", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        run_evaluation(
            split=args.split,
            chunk_sizes=args.chunk_sizes,
            embedding_models=args.embedding_models,
            max_cost_usd=args.max_cost_usd,
            run_answers=args.answers,
            run_judge=args.judge,
            allow_rerun=args.allow_rerun,
            output=args.output,
        )
    except (RuntimeError, ValueError, FileNotFoundError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
