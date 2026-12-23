import pytest

from experiments.finetune_embeddings import (
    TrainingPair,
    build_training_pairs,
    evaluate_holdout_checkpoint,
    make_topic_balanced_batches,
    topic_for_training_ticket,
)


def article(article_id, topic_id, language="en"):
    return {
        "id": article_id,
        "topic_id": topic_id,
        "language": language,
        "title": f"Guide for {topic_id}",
        "body": f"How to troubleshoot {topic_id}.",
    }


def test_training_pairs_use_only_dev_queries_and_mappable_train_labels():
    articles = [
        article("kb-billing-en", "billing_invoices"),
        article("kb-rate-en", "api_rate_limits"),
        article("kb-export-en", "data_export"),
    ]
    dev_queries = [
        {
            "id": "dev-1",
            "ticket_text": "The invoice is incorrect; how can I check?",
            "language": "en",
            "relevant_topic_id": "billing_invoices",
            "same_language_article_id": "kb-billing-en",
        }
    ]
    train_tickets = [
        {
            "id": "train-1",
            "subject": "Rate limit reached",
            "body": "The endpoint returns 429.",
        },
        {
            "id": "train-2",
            "subject": "Webhook failed",
            "body": "The endpoint returns 500.",
        },
        {
            "id": "train-3",
            "subject": "CSV export is incomplete",
            "body": "The downloaded export has missing rows.",
        },
    ]
    train_labels = [
        {
            "id": "train-1",
            "language": "en",
            "product_area": "api",
        },
        {
            "id": "train-2",
            "language": "en",
            "product_area": "api",
        },
        {
            "id": "train-3",
            "language": "en",
            "product_area": "web_app",
        },
    ]

    pairs = build_training_pairs(
        dev_queries, train_tickets, train_labels, articles
    )

    assert [(pair.source, pair.topic_id) for pair in pairs] == [
        ("kb_eval_dev", "billing_invoices"),
        ("train", "api_rate_limits"),
        ("train", "data_export"),
    ]
    assert all(pair.positive.startswith("Guide for ") for pair in pairs)


def test_training_topic_mapping_skips_ambiguous_labels():
    ticket = {"subject": "Webhook API returns 500", "body": "Unexpected error."}
    label = {"product_area": "api"}

    assert topic_for_training_ticket(ticket, label) is None


def test_topic_balanced_batches_are_reproducible_without_duplicate_topics():
    pairs = [
        TrainingPair(f"query-{index}", f"article-{index}", topic, "train")
        for topic in ("billing", "login", "roles")
        for index in range(2)
    ]

    first = make_topic_balanced_batches(pairs, batch_size=3, seed=7)
    second = make_topic_balanced_batches(pairs, batch_size=3, seed=7)

    assert first == second
    for batch in first:
        topics = [pairs[index].topic_id for index in batch]
        assert len(topics) == len(set(topics))


def test_topic_balanced_batches_reject_insufficient_topic_diversity():
    pairs = [
        TrainingPair("one", "article", "topic", "train"),
        TrainingPair("two", "article", "topic", "train"),
    ]

    with pytest.raises(ValueError, match="two topics"):
        make_topic_balanced_batches(pairs)


def test_holdout_rerun_is_rejected_before_loading_model_or_split(
    monkeypatch, tmp_path
):
    marker = tmp_path / ".holdout_ran"
    marker.write_text("already used", encoding="utf-8")
    monkeypatch.setattr(
        "experiments.finetune_embeddings.REPORTS_DIR", tmp_path
    )

    with pytest.raises(RuntimeError, match="already been accessed"):
        evaluate_holdout_checkpoint(output_dir=tmp_path / "missing-output")
