# Multilingual SaaS Support Triage

LIVE DEMO: <to be added by author>

## Frozen data policy

The holdout and test splits, plus the train split, are frozen. Their
line-ending-normalized SHA-256 hashes are recorded in `data/SPLITS.lock` and
checked by pytest so Windows and Unix checkouts agree. If a frozen
split changes for any reason, treat that split as burned, create a fresh split
under a new name, and lock it only after recording the change and the reason.

A clean-room portfolio project: triage Nimbus support tickets (English, German, French, Spanish) with deterministic safety rules + schema-validated LLM extraction, plus evaluation and a scikit-learn baseline.

**Nimbus** and all tickets/labels are fictional and synthetic for this project (no real customer or third-party assignment data).

## How it works

1. **Preprocess:** strip quoted/forwarded history so old incidents cannot re-trigger escalation.
2. **Deterministic escalation (Python, not the LLM):** named regex rules detect `service_wide_outage`, `data_exposure`, and `credential_leak`. They set `escalation_required`, `escalation_rule`, `escalation_evidence`, and `send_to_oncall`. The model cannot override routing (prompt-injection resistant for escalation).
3. **LLM extraction:** model returns 5 strict fields — `language`, `issue_type`, `priority`, `product_area`, `summary` (JSON Schema, `additionalProperties: false`, enums). Invalid output triggers a bounded retry with validation feedback; persistent failure raises.
4. **Grounded answer (RAG):** non-escalated tickets retrieve relevant KB passages and draft a schema-validated answer with article citations. Ticket and article text are delimited as untrusted data; citations are checked against retrieved article IDs.
5. **Evaluation:** scores field accuracy/mismatches, latency, tokens, and estimated API cost against gold labels (`summary` not scored).

**Safety invariant:** when deterministic rules require escalation, the answer
pipeline returns routing information with `draft=None` and calls neither the
retriever nor an LLM. No model output can alter routing.

Label/taxonomy rules live in `data/triage_policy.md`; schema in `data/schema.json`.

## Project layout

```text
data/
  triage_policy.md, schema.json
  kb/                                           # 32 synthetic articles, 8 topics x 4 languages
  kb_eval_dev.jsonl                             # 60 retrieval queries, 15/lang
  kb_eval_holdout.jsonl                         # 24 frozen retrieval queries, 6/lang
  hard_tickets.jsonl                            # 40 messy synthetic tickets; labels unreviewed
  judge_sample.csv                              # 20 dev examples; human_label starts empty
  tickets.jsonl / gold_labels.jsonl             # dev: 40 (10/lang), used for tuning
  holdout_tickets.jsonl / holdout_labels.jsonl  # holdout: 16 (4/lang), frozen
  train_tickets.jsonl / train_labels.jsonl      # train: 360, synthetic/balanced
  test_tickets.jsonl / test_labels.jsonl        # test: 80, synthetic/balanced
src/
  escalation.py        # quote strip, negation/resolved handling, rules
  llm_client.py        # injectable extractor (chat completions)
  schema_validation.py
  triage.py            # pipeline + retry
  evaluate.py          # LLM evaluation/scoring
  evaluate_rag.py      # retrieval metrics, comparisons, optional answer judge
  baseline.py          # sklearn baseline (side-by-side, not in pipeline)
  rag/                 # chunking, embedding providers, Qdrant, retrieval, grounded answers
scripts/
  generate_large_dataset.py
  generate_kb.py                                # deterministic new KB/data generation
  index_kb.py                                   # local Qdrant indexing CLI
  judge_agreement.py                            # human-vs-judge agreement
tests/                 # offline, no API calls
reports/               # generated JSON reports (gitignored)
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt          # pytest, jsonschema, openai, scikit-learn
cp .env.example .env                     # set OPENAI_API_KEY=...
set -a; source .env; set +a
```

`OPENAI_API_KEY` is needed only for live LLM evaluation or OpenAI embeddings;
tests, the fake embedder, and the sklearn baseline do not use it. Optional local
multilingual embeddings are isolated in `requirements-experiments.txt`.

## Run (end-to-end)

```bash
# 1) Offline checks
python -m pytest -q

# 2) (Optional) regenerate expanded synthetic train/test data
python scripts/generate_large_dataset.py

# 3) LLM evaluation (1 API call per ticket; costs tokens)
python -m src.evaluate --split dev --limit 4   # smoke test
python -m src.evaluate --split dev            # -> reports/dev_report.json
python -m src.evaluate --split holdout        # -> reports/holdout_report.json
python -m src.evaluate --split test           # -> reports/test_report.json (80 calls)

# 4) Scikit-learn baseline (local, no API/cost), predicts issue_type & product_area
python -m src.baseline                        # train->test, -> reports/baseline_test_report.json
python -m src.baseline --train-split dev --test-split holdout  # illustrative small-data compare
python -m src.baseline --llm-report reports/test_report.json   # delta vs LLM on test split

# 5) Generate the new synthetic KB and retrieval datasets (creates files once)
python scripts/generate_kb.py

# 6) Index the KB locally without API calls
python -m scripts.index_kb --provider fake

# 7) Compare retrieval configurations offline; API-backed options are skipped without a key
python -m src.evaluate_rag --split dev --max-cost-usd 1

# 8) Optional answer drafting and LLM groundedness judge (uses API; max-cost guarded)
python -m src.evaluate_rag --split dev --answers --judge --max-cost-usd 1
python -m scripts.judge_agreement --input data/judge_sample.csv
```

`src.evaluate` options: `--model gpt-4o-mini` (default), `--output <path>`. Pricing constants are in `src/evaluate.py` (update before reporting cost). Reports are printed and saved as JSON.

## API and container

The FastAPI app exposes `GET /health`, `POST /triage`, and `POST /answer`.
Requests require `id`, `subject`, and `body`; unknown fields are rejected.
`API_KEY` optionally protects both POST routes with an `X-API-Key` header,
and `MAX_REQUEST_BYTES` limits request bodies. Invalid `Content-Length` values
are rejected, and malformed model responses or negative retry settings fail
explicitly. The default triage and answer providers use OpenAI, so set
`OPENAI_API_KEY` before calling those routes.

Build the local vector index before using `/answer`, with the same embedding
provider and dimensions configured for the API:

```bash
python -m scripts.index_kb --provider fake
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

For Docker Compose, first create `.env` from `.env.example`, then index into
the persistent Compose volume and start the API:

```bash
docker compose run --rm api python -m scripts.index_kb --provider fake
docker compose up --build
```

The API is available at `http://localhost:8000`; `/docs` provides the
interactive OpenAPI page. If `API_KEY` is configured, send it as
`X-API-Key`. The container runs as a non-root user and persists its local
Qdrant data in the `qdrant_data` volume. Tests and CI are offline; CI lints,
runs pytest, and builds the image.

Screenshots from the local walkthrough:

![Nimbus API Swagger documentation](docs/screenshots/api-swagger.png)

![Nimbus API health response](docs/screenshots/api-health.png)

Deployment assumptions and preflight checks are documented in
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). No deployment is configured.
For clone/setup commands and local operating steps, see
[docs/RUNBOOK.md](docs/RUNBOOK.md); interview notes are in
[docs/INTERVIEW.md](docs/INTERVIEW.md).

## Optional embedding experiment

The CPU fine-tuning experiment uses only `kb_eval_dev` and the classification
`train` split. It is isolated under `experiments/` and clearly reports that
development metrics are in-sample. Follow its README and one-time holdout
instructions before running:

```bash
python -m pip install -r experiments/requirements-experiments.txt
python -m experiments.finetune_embeddings
```

See [experiments/README.md](experiments/README.md) for limitations and the
separate final holdout command.

## Data splits

| Split | Size | Purpose |
|---|---:|---|
| `dev` | 40 (10/lang) | Tuning/prompt iteration (**in-sample**) |
| `holdout` | 16 (4/lang) | Written after prompt freeze; untouched generalization check |
| `train` | 360 (90/lang) | Synthetic, balanced (18/class/lang) for sklearn baseline |
| `test` | 80 (20/lang) | Synthetic, balanced (4/class/lang) for sklearn baseline |
| `kb_eval_dev` | 60 (15/lang) | Synthetic KB retrieval development queries |
| `kb_eval_holdout` | 24 (6/lang) | Frozen synthetic KB retrieval evaluation queries |
| `hard_tickets` | 40 (10/lang) | Messy synthetic cases; labels are author-unreviewed |

`train`/`test` are template-generated from the clarified policy with escalation labels verified against `src/escalation.py`. They are disjoint from dev/holdout and from each other, and use disjoint template texts (no exact/normalized template leakage) to avoid inflating baseline scores. Regenerate with `python scripts/generate_large_dataset.py`. **Do not tune on `holdout` or `test`;** if you change the system after seeing them, treat that split as burned and create a fresh one.

The KB articles and retrieval queries are synthetic and generated offline by
`scripts/generate_kb.py`. The `kb_eval_holdout` file is hash-locked in
`data/SPLITS.lock`; do not regenerate or tune on it. Hard-ticket labels are
author-unreviewed and must be reviewed by hand before reporting results. The
generator refuses to overwrite an existing file if its contents differ.
RAG evaluation compares configured chunk sizes and embedding options, prints
recall@k/MRR and latency, and writes JSON under `reports/`. The holdout may be
run once; repeating it requires `--allow-rerun` and marks it as burned. The
judge-label CSV is created with blank human labels; only fill those labels
after manually reviewing the examples.

## Results (from generated reports, `gpt-4o-mini`)

| Field | Dev 40 (in-sample) | Holdout 16 (untouched) | Test 80 (synthetic, author-run) |
|---|---:|---:|---:|
| Language | 100.0% | 100.0% | 100.0% (80/80) |
| Issue type | 97.5% (39/40) | 100.0% | 100.0% (80/80) |
| Priority | 100.0% | 100.0% | 100.0% (80/80) |
| Product area | 95.0% (38/40) | 100.0% | 90.0% (72/80) |
| Escalation | 100.0% | 100.0% | 100.0% (80/80) |

- **Dev mismatches:** t06 `issue_type bug!=login`, `product_area web_app!=authentication`; t40 `product_area general!=web_app`.
- **Test mismatches (author-provided run):** product area was predicted as `general` instead of `web_app` for de-test-013, en-test-013, fr-test-013, de-test-015, es-test-015, fr-test-015, es-test-013, and en-test-015.
- **Test 95% Wilson intervals (n=80):** language, issue type, priority, and escalation each 80/80, interval [0.9542, 1.0000]; product area 72/80, interval [0.8149, 0.9485].
- **Test cost and latency (author-provided run):** estimated API cost $0.025765; 156,333 input tokens and 3,858 output tokens; mean latency 1,489.5 ms, p50 1,328.5 ms, maximum 8,991.3 ms.
- **Cost/latency (approx., dev/holdout):** dev ~$0.0130 (78.6k in / 2.1k out tokens), holdout ~$0.0052.
- **Interpretation:** deterministic escalation stayed 100% on this synthetic test set (safety layer works independently of the LLM). Dev is in-sample and was improved through iteration/taxonomy clarification (earlier runs were lower before fixing ambiguities like how-to-vs-billing intent and multi-user access incidents vs login); holdout reflects the clarified policy on untouched data. Treat results as local runs, not benchmarks.

## Scikit-learn baseline

- **What:** `TfidfVectorizer(analyzer="char_wb", ngram_range=(1,2)) + LogisticRegression(max_iter=1000, class_weight="balanced", random_state=0)` predicting `issue_type` and `product_area`, evaluated side-by-side (accuracy, macro/weighted F1, per-class precision/recall, confusion matrix, inference time). **Not** wired into `src/triage.py` and no API cost.
- **Current results (regenerated, disjoint train/test templates):** train 360 -> test 80 gives **issue_type 83.8% (67/80, macro F1 0.827)** and **product_area 76.2% (61/80, macro F1 0.725)** at ~0.2 ms/ticket. Dev 40 -> holdout 16 (small/imbalanced, illustrative): 43.8% on both targets (macro F1 ~0.31–0.35) vs LLM holdout 100%.
- **Caveat:** train/test are synthetic and template-structured (now without template leakage), so scores do not represent real-ticket performance and labels are not human-reviewed. The dev/holdout comparison is limited by data size/coverage. A strong “LLM vs supervised” claim needs a few hundred real, reviewed tickets and a fresh untouched test set.

## Design decisions & limitations

- **Safety first:** escalation/routing is deterministic, tested, and non-overridable; escalated tickets bypass retrieval and answer generation.
- **Grounding boundary:** answer output is schema-checked, citations must reference retrieved articles, and persistent validation failures return an empty draft with insufficient context.
- **Robust input handling:** quoted/forwarded history removed; negated/resolved and single-customer cases suppressed to reduce false escalations (regex can still miss paraphrases or over-trigger).
- **Strict contract:** JSON Schema boundary + bounded validation retries with token accounting; policy lives in data.
- **Limits:** summaries unscored, simple bounded retries (no cache/confidence/fallback), accent/case normalization is not full language handling, cost/latency are single-run measurements, no PII/real feed/persistence.
