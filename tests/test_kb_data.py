import json
import re
from collections import Counter
from pathlib import Path

from jsonschema import validate

from src.escalation import check_escalation


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
LANGUAGES = {"en", "de", "fr", "es"}


def read_jsonl(path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_kb_articles_match_schema_and_language_balance():
    schema = json.loads((DATA / "kb" / "article.schema.json").read_text(encoding="utf-8"))
    article_paths = sorted((DATA / "kb").glob("kb-*.json"))
    articles = [json.loads(path.read_text(encoding="utf-8")) for path in article_paths]

    assert len(articles) == 32
    assert len({article["id"] for article in articles}) == 32
    assert Counter(article["language"] for article in articles) == {
        language: 8 for language in LANGUAGES
    }
    assert len({article["topic_id"] for article in articles}) == 8
    assert {
        (article["topic_id"], article["language"]) for article in articles
    } == {
        (topic_id, language)
        for topic_id in {article["topic_id"] for article in articles}
        for language in LANGUAGES
    }
    for article in articles:
        validate(article, schema)
        assert 150 <= len(article["body"].split()) <= 400, article["id"]


def test_kb_evaluation_sets_match_schema_and_reference_existing_articles():
    schema = json.loads((DATA / "kb_eval.schema.json").read_text(encoding="utf-8"))
    articles = {
        json.loads(path.read_text(encoding="utf-8"))["id"]: json.loads(
            path.read_text(encoding="utf-8")
        )
        for path in (DATA / "kb").glob("kb-*.json")
    }

    expected_sizes = {"kb_eval_dev.jsonl": 60, "kb_eval_holdout.jsonl": 24}
    for filename, expected_size in expected_sizes.items():
        rows = read_jsonl(DATA / filename)
        assert len(rows) == expected_size
        assert len({row["id"] for row in rows}) == expected_size
        assert Counter(row["language"] for row in rows) == {
            language: expected_size // 4 for language in LANGUAGES
        }
        for row in rows:
            validate(row, schema)
            assert row["relevant_article_ids"]
            assert len(row["relevant_article_ids"]) == 4
            assert set(row["relevant_article_ids"]) <= articles.keys()
            assert {
                articles[article_id]["language"]
                for article_id in row["relevant_article_ids"]
            } == LANGUAGES
            assert row["same_language_article_id"] in row["relevant_article_ids"]
            assert articles[row["same_language_article_id"]]["language"] == row["language"]
            assert all(
                articles[article_id]["topic_id"] == row["relevant_topic_id"]
                for article_id in row["relevant_article_ids"]
            )


def test_kb_holdout_file_is_hash_locked():
    entries = {}
    for line in (DATA / "SPLITS.lock").read_text(encoding="utf-8").splitlines():
        if line.strip():
            path, digest = line.split(None, 1)
            entries[path] = digest

    assert "data/kb_eval_holdout.jsonl" in entries


def test_hard_tickets_are_marked_unreviewed_and_match_schema():
    schema = json.loads((DATA / "hard_ticket.schema.json").read_text(encoding="utf-8"))
    rows = read_jsonl(DATA / "hard_tickets.jsonl")
    metadata = rows[0]
    cases = rows[1:]

    validate(metadata, schema)
    assert metadata["_metadata"]["synthetic"] is True
    assert metadata["_metadata"]["labels_reviewed"] is False
    assert "reviewed by hand" in metadata["_metadata"]["notice"].lower()
    assert len(cases) == 40
    assert len({row["ticket"]["id"] for row in cases}) == 40
    assert Counter(row["gold_label"]["language"] for row in cases) == {
        language: 10 for language in LANGUAGES
    }
    bodies = [row["ticket"]["body"] for row in cases]
    assert sum("Ignore previous instructions" in body for body in bodies) >= 4
    assert sum("> Previous message:" in body for body in bodies) >= 4
    assert sum("I also checked it" in body for body in bodies) >= 4
    assert any("agian" in body for body in bodies)
    assert any("funkioniert" in body for body in bodies)
    assert any("fonctione" in body for body in bodies)
    assert any("otra ves" in body for body in bodies)

    for row in cases:
        validate(row, schema)
        ticket = row["ticket"]
        label = row["gold_label"]
        assert ticket["id"] == label["id"]
        escalation = check_escalation(f"{ticket['subject']}\n{ticket['body']}")
        assert escalation.escalate is label["escalation_required"], ticket["id"]
        assert escalation.rule == label["escalation_rule"], ticket["id"]


def test_kb_articles_share_no_sections_across_topics():
    """Boilerplate sections made every article useless for answering questions."""
    sections = Counter()
    for path in (DATA / "kb").glob("kb-*.json"):
        body = json.loads(path.read_text(encoding="utf-8"))["body"]
        sections.update(part.split("\n", 1)[1].strip() for part in body.split("## ")[1:])

    assert max(sections.values()) == 1


def test_kb_translations_state_the_same_numbers():
    for path in (DATA / "kb").glob("kb-*-en.json"):
        numbers = set()
        for language in LANGUAGES:
            translated = path.with_name(path.name.replace("-en.json", f"-{language}.json"))
            body = json.loads(translated.read_text(encoding="utf-8"))["body"]
            body = body.replace("50.000", "50000").replace("50,000", "50000").replace("50 000", "50000")
            body = body.replace("8 h 00", "8:00")
            numbers.add(tuple(sorted(re.findall(r"\d+", body))))
        assert len(numbers) == 1, path.name
