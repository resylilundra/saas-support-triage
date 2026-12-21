"""CPU-friendly multilingual embedding fine-tuning on synthetic support data."""

from __future__ import annotations

import argparse
import json
import random
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from src import config
from src.evaluate import load_jsonl
from src.evaluate_rag import compute_retrieval_metrics, use_holdout_once
from src.rag.chunk import chunk_fixed_size


ROOT = config.PROJECT_ROOT
DATA = ROOT / "data"
ARTICLES_DIR = DATA / "kb"
DEV_PATH = DATA / "kb_eval_dev.jsonl"
HOLDOUT_PATH = DATA / "kb_eval_holdout.jsonl"
TRAIN_TICKETS_PATH = DATA / "train_tickets.jsonl"
TRAIN_LABELS_PATH = DATA / "train_labels.jsonl"
REPORTS_DIR = ROOT / "reports"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_OUTPUT_DIR = ROOT / "experiments" / "output"
TOP_K = 5

_RESET_TERMS = re.compile(
    r"\b(reset|password|passwort|zurücksetz\w*|"
    r"mot de passe|réinitial\w*|contraseña|restablec\w*)\b",
    re.IGNORECASE,
)
_LOGIN_TERMS = re.compile(
    r"\b(sso|single sign|identity provider|identitätsanbieter|"
    r"fournisseur d'identité|proveedor de identidad|login|sign.?in|"
    r"anmeld\w*|connexion|inicio de sesión)\b",
    re.IGNORECASE,
)
_EXPORT_TERMS = re.compile(
    r"\b(export\w*|csv|download\w*|herunterlad\w*|"
    r"télécharg\w*|descarg\w*|exportación|exporter)\b",
    re.IGNORECASE,
)
_RATE_LIMIT_TERMS = re.compile(
    r"\b(429|rate.?limit\w*|quota\w*|ratenlimit\w*|"
    r"limite de débit|límite de solicitudes)\b",
    re.IGNORECASE,
)

_DIRECT_AREA_TOPICS = {
    "billing": "billing_invoices",
    "integrations": "integrations",
    "notifications": "notifications",
}


@dataclass(frozen=True)
class TrainingPair:
    query: str
    positive: str
    topic_id: str
    source: str


def _article_text(article: Mapping[str, Any]) -> str:
    return f"{article['title']}\n\n{article['body']}"


def _load_articles(data_dir: Path = DATA) -> list[dict[str, Any]]:
    article_paths = sorted((data_dir / "kb").glob("kb-*.json"))
    if not article_paths:
        raise FileNotFoundError(f"No KB articles found under {data_dir / 'kb'}.")
    return [
        json.loads(path.read_text(encoding="utf-8")) for path in article_paths
    ]


def topic_for_training_ticket(
    ticket: Mapping[str, Any], label: Mapping[str, Any]
) -> str | None:
    """Map only clearly matching train labels to an available KB topic."""
    area = label["product_area"]
    text = f"{ticket['subject']}\n{ticket['body']}"
    if area in _DIRECT_AREA_TOPICS:
        return _DIRECT_AREA_TOPICS[area]
    if area == "authentication":
        if _RESET_TERMS.search(text):
            return "password_reset"
        if _LOGIN_TERMS.search(text):
            return "login_sso"
    elif area == "web_app" and _EXPORT_TERMS.search(text):
        return "data_export"
    elif area == "api" and _RATE_LIMIT_TERMS.search(text):
        return "api_rate_limits"
    elif area == "admin_console":
        return "user_roles"
    return None


def build_training_pairs(
    dev_queries: Sequence[Mapping[str, Any]],
    train_tickets: Sequence[Mapping[str, Any]],
    train_labels: Sequence[Mapping[str, Any]],
    articles: Sequence[Mapping[str, Any]],
) -> list[TrainingPair]:
    """Create positives solely from KB dev queries and the train ticket split."""
    articles_by_id = {article["id"]: article for article in articles}
    articles_by_topic_language = {
        (article["topic_id"], article["language"]): article
        for article in articles
    }
    pairs: list[TrainingPair] = []

    for query in dev_queries:
        article = articles_by_id.get(query["same_language_article_id"])
        if (
            article is None
            or article["topic_id"] != query["relevant_topic_id"]
            or article["language"] != query["language"]
        ):
            raise ValueError(f"Invalid same-language KB article for {query['id']}.")
        pairs.append(
            TrainingPair(
                query=query["ticket_text"],
                positive=_article_text(article),
                topic_id=query["relevant_topic_id"],
                source="kb_eval_dev",
            )
        )

    tickets_by_id = {ticket["id"]: ticket for ticket in train_tickets}
    for label in train_labels:
        ticket = tickets_by_id.get(label["id"])
        if ticket is None:
            raise ValueError(f"Train label {label['id']} has no matching ticket.")
        topic_id = topic_for_training_ticket(ticket, label)
        if topic_id is None:
            continue
        article = articles_by_topic_language.get((topic_id, label["language"]))
        if article is None:
            continue
        pairs.append(
            TrainingPair(
                query=f"{ticket['subject']}\n{ticket['body']}",
                positive=_article_text(article),
                topic_id=topic_id,
                source="train",
            )
        )
    if not pairs:
        raise ValueError("No training pairs could be built from allowed sources.")
    return pairs


def make_topic_balanced_batches(
    pairs: Sequence[TrainingPair],
    *,
    batch_size: int = 8,
    seed: int = 13,
) -> list[list[int]]:
    """Batch different topics together to reduce false in-batch negatives."""
    if batch_size < 2:
        raise ValueError("batch_size must be at least 2.")
    grouped: dict[str, list[int]] = defaultdict(list)
    for index, pair in enumerate(pairs):
        grouped[pair.topic_id].append(index)
    if len(grouped) < 2:
        raise ValueError("At least two topics are required for contrastive training.")

    rng = random.Random(seed)
    for indices in grouped.values():
        rng.shuffle(indices)

    batches: list[list[int]] = []
    while True:
        active_topics = [topic for topic, indices in grouped.items() if indices]
        if len(active_topics) < 2:
            break
        rng.shuffle(active_topics)
        batch = [
            grouped[topic].pop()
            for topic in active_topics[:batch_size]
        ]
        batches.append(batch)
    return batches


def _load_train_data(
    data_dir: Path = DATA,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    return (
        load_jsonl(data_dir / "kb_eval_dev.jsonl"),
        load_jsonl(data_dir / "train_tickets.jsonl"),
        load_jsonl(data_dir / "train_labels.jsonl"),
    )


def _retrieval_rankings(
    model: Any,
    articles: Sequence[Mapping[str, Any]],
    queries: Sequence[Mapping[str, Any]],
    *,
    batch_size: int = 32,
) -> dict[str, list[str]]:
    import numpy as np

    chunks = [
        chunk
        for article in articles
        for chunk in chunk_fixed_size(article, size=600, overlap=100)
    ]
    chunk_vectors = model.encode(
        [chunk.text for chunk in chunks],
        batch_size=batch_size,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    query_vectors = model.encode(
        [query["ticket_text"] for query in queries],
        batch_size=batch_size,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    if len(chunk_vectors) != len(chunks) or len(query_vectors) != len(queries):
        raise ValueError("Embedding count did not match the requested input count.")
    scores = np.asarray(query_vectors) @ np.asarray(chunk_vectors).T

    ranked: dict[str, list[str]] = {}
    for query_index, query in enumerate(queries):
        best_score_by_article: dict[str, float] = {}
        for chunk_index, chunk in enumerate(chunks):
            score = float(scores[query_index, chunk_index])
            previous = best_score_by_article.get(chunk.article_id)
            if previous is None or score > previous:
                best_score_by_article[chunk.article_id] = score
        ranked[query["id"]] = sorted(
            best_score_by_article,
            key=lambda article_id: (-best_score_by_article[article_id], article_id),
        )[:TOP_K]
    return ranked


def compare_models(
    baseline_model: Any,
    tuned_model: Any,
    queries: Sequence[Mapping[str, Any]],
    articles: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    baseline_rankings = _retrieval_rankings(baseline_model, articles, queries)
    tuned_rankings = _retrieval_rankings(tuned_model, articles, queries)
    return {
        "queries": len(queries),
        "baseline_model": MODEL_NAME,
        "fine_tuned_model": "local experiment checkpoint",
        "baseline_metrics": compute_retrieval_metrics(queries, baseline_rankings),
        "fine_tuned_metrics": compute_retrieval_metrics(queries, tuned_rankings),
    }


def _train_model(
    pairs: Sequence[TrainingPair],
    *,
    model_output: Path,
    epochs: int,
    batch_size: int,
    seed: int,
) -> tuple[Any, dict[str, int | float]]:
    import torch
    from sentence_transformers import InputExample, SentenceTransformer, losses
    from torch.utils.data import DataLoader

    batches = make_topic_balanced_batches(pairs, batch_size=batch_size, seed=seed)
    examples = [
        InputExample(texts=[pair.query, pair.positive]) for pair in pairs
    ]
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    train_loader = DataLoader(
        examples,
        batch_sampler=batches,
        collate_fn=model.smart_batching_collate,
    )
    loss = losses.MultipleNegativesRankingLoss(model)
    torch.manual_seed(seed)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5)
    started = time.perf_counter()
    for _ in range(epochs):
        model.train()
        for features, labels in train_loader:
            optimizer.zero_grad()
            loss_value = loss(features, labels)
            loss_value.backward()
            optimizer.step()
    model.save(str(model_output))
    duration = time.perf_counter() - started
    tuned_model = SentenceTransformer(str(model_output), device="cpu")
    return tuned_model, {
        "pairs_total": len(pairs),
        "pairs_used": sum(len(batch) for batch in batches),
        "batches_per_epoch": len(batches),
        "epochs": epochs,
        "batch_size": batch_size,
        "training_seconds": round(duration, 2),
    }


def run_experiment(
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    epochs: int = 1,
    batch_size: int = 8,
    seed: int = 13,
    evaluate_holdout: bool = False,
    allow_rerun: bool = False,
) -> dict[str, Any]:
    if epochs < 1:
        raise ValueError("epochs must be at least 1.")
    if batch_size < 2:
        raise ValueError("batch_size must be at least 2.")
    if evaluate_holdout and (REPORTS_DIR / ".holdout_ran").exists() and not allow_rerun:
        raise RuntimeError(
            "The RAG holdout has already been accessed. Use --allow-rerun only "
            "if you accept that the split is burned."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    dev_queries, train_tickets, train_labels = _load_train_data()
    articles = _load_articles()
    pairs = build_training_pairs(
        dev_queries, train_tickets, train_labels, articles
    )
    pair_source_counts = {
        source: sum(pair.source == source for pair in pairs)
        for source in ("kb_eval_dev", "train")
    }

    from sentence_transformers import SentenceTransformer

    tuned_model, training_stats = _train_model(
        pairs,
        model_output=output_dir / "fine-tuned-model",
        epochs=epochs,
        batch_size=batch_size,
        seed=seed,
    )
    baseline_model = SentenceTransformer(MODEL_NAME, device="cpu")
    dev_comparison = compare_models(
        baseline_model, tuned_model, dev_queries, articles
    )
    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "synthetic multilingual KB retrieval fine-tuning",
        "model_name": MODEL_NAME,
        "device": "cpu",
        "training_sources": ["kb_eval_dev", "train"],
        "training_pair_counts": pair_source_counts,
        "training": training_stats,
        "dev_comparison_in_sample": dev_comparison,
    }
    dev_report_path = output_dir / "dev_report.json"
    dev_report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if evaluate_holdout:
        if REPORTS_DIR.joinpath(".holdout_ran").exists() and not allow_rerun:
            raise RuntimeError(
                "The RAG holdout has already been accessed; refusing another run."
            )
        use_holdout_once(REPORTS_DIR / ".holdout_ran", allow_rerun=allow_rerun)
        holdout_queries = load_jsonl(HOLDOUT_PATH)
        report["holdout_comparison"] = compare_models(
            baseline_model, tuned_model, holdout_queries, articles
        )
        (output_dir / "holdout_report.json").write_text(
            json.dumps(report["holdout_comparison"], ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8",
        )
    return report


def evaluate_holdout_checkpoint(
    *,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    allow_rerun: bool = False,
) -> dict[str, Any]:
    """Evaluate an existing dev-trained checkpoint on the holdout once."""
    marker = REPORTS_DIR / ".holdout_ran"
    if marker.exists() and not allow_rerun:
        raise RuntimeError(
            "The RAG holdout has already been accessed. Pass --allow-rerun only "
            "if you accept that the split is burned."
        )
    model_path = output_dir / "fine-tuned-model"
    if not model_path.is_dir() or not (output_dir / "dev_report.json").is_file():
        raise FileNotFoundError(
            "No completed dev experiment was found. Run the default experiment first."
        )

    from sentence_transformers import SentenceTransformer

    baseline_model = SentenceTransformer(MODEL_NAME, device="cpu")
    tuned_model = SentenceTransformer(str(model_path), device="cpu")
    articles = _load_articles()
    use_holdout_once(marker, allow_rerun=allow_rerun)
    holdout_queries = load_jsonl(HOLDOUT_PATH)
    comparison = compare_models(
        baseline_model, tuned_model, holdout_queries, articles
    )
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "synthetic multilingual KB retrieval fine-tuning",
        "training_sources": ["kb_eval_dev", "train"],
        "holdout_comparison": comparison,
    }
    (output_dir / "holdout_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument(
        "--evaluate-holdout",
        action="store_true",
        help="Evaluate holdout at the end of this train-and-dev run.",
    )
    parser.add_argument(
        "--evaluate-holdout-only",
        action="store_true",
        help="Evaluate an existing dev-trained checkpoint without retraining.",
    )
    parser.add_argument(
        "--allow-rerun",
        action="store_true",
        help="Explicitly allow rerunning an already accessed holdout.",
    )
    args = parser.parse_args()
    if args.evaluate_holdout and args.evaluate_holdout_only:
        parser.error("Choose either --evaluate-holdout or --evaluate-holdout-only.")
    if args.evaluate_holdout_only:
        report = evaluate_holdout_checkpoint(
            output_dir=args.output_dir,
            allow_rerun=args.allow_rerun,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    report = run_experiment(
        output_dir=args.output_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        seed=args.seed,
        evaluate_holdout=args.evaluate_holdout,
        allow_rerun=args.allow_rerun,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
