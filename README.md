# Multilingual SaaS Support Triage

## Frozen data policy

The holdout and test splits, plus the train split, are frozen. Their
line-ending-normalized SHA-256 hashes are recorded in `data/SPLITS.lock` and
checked by pytest so Windows and Unix checkouts agree. If a frozen
split changes for any reason, treat that split as burned, create a fresh split
under a new name, and lock it only after recording the change and the reason.

Recorded change: 12 `train` labels (questions about the difference between
plans) moved from `general` to `billing` to follow `data/triage_policy.md`, and
their hash was relocked. `train` is only used for fitting; the evaluation splits
(`holdout`, `test`, `kb_eval_holdout`) are unchanged.

A clean-room portfolio project: triage Nimbus support tickets (English, German, French, Spanish) with deterministic safety rules + schema-validated LLM extraction, plus evaluation and a scikit-learn baseline.

**Nimbus** and all tickets/labels are fictional and synthetic for this project (no real customer or third-party assignment data).

## How it works

1. **Preprocess:** strip quoted/forwarded history so old incidents cannot re-trigger escalation or reach the model. New text below a `>` quote is kept.
2. **Deterministic escalation (Python, not the LLM):** named regex rules detect `service_wide_outage`, `data_exposure`, and `credential_leak`. They set `escalation_required`, `escalation_rule`, `escalation_evidence`, and `send_to_oncall`. The model cannot override routing (prompt-injection resistant for escalation).
3. **LLM extraction:** model returns 5 strict fields — `language`, `issue_type`, `priority`, `product_area`, `summary` (JSON Schema, `additionalProperties: false`, enums). Invalid output triggers a bounded retry with validation feedback; persistent failure raises, unless the ticket is escalated: then the on-call routing is still returned, with null model fields and `extraction_error` set.
4. **Grounded answer (RAG):** non-escalated tickets retrieve relevant KB passages and draft a schema-validated answer with article citations. Ticket and article text are delimited as untrusted data; citations are checked against retrieved article IDs.
5. **Quality control:** a second model (`REVIEW_MODEL`) checks that each draft is supported by its articles and answers the question. A rejected draft is rewritten once (`ANSWER_MAX_REWRITES`); if it fails again, or the review itself fails, the draft is withheld and `needs_human_review` is true.
6. **Evaluation:** scores field accuracy/mismatches, latency, tokens, and estimated API cost against gold labels (`summary` not scored).

**Safety invariant:** when deterministic rules require escalation, the answer
pipeline returns routing information with `draft=None` and calls neither the
retriever nor an LLM. No model output can alter routing.

Label/taxonomy rules live in `data/triage_policy.md`; schema in `data/schema.json`.

## Architecture

```text
ticket (+ optional screenshot)
            |
            v
 preprocess -> deterministic escalation -----> on-call route, no LLM/RAG/draft
            |
            v
 vision evidence (untrusted) -> schema-validated extraction -> vector retrieval
                                                               |
                                                               v
                                                grounded draft + checked citations
                                                               |
                                                               v
                                       second-model review -> rewrite once -> person

LLM calls: bounded validation retry -> transient-failure fallback -> SQLite cache
```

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
   vision.py             # optional screenshot UI-evidence extraction
scripts/
  generate_large_dataset.py
  generate_kb.py                                # deterministic new KB/data generation
  kb_content.py                                 # article text in four languages
  index_kb.py                                   # local Qdrant indexing CLI
   judge_agreement.py                            # human-vs-judge agreement
   generate_screenshots.py                       # 12 synthetic screenshot fixtures
tests/                 # offline, no API calls
reports/               # generated JSON reports (gitignored)
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt          # core, API, and test dependencies
pip install -r requirements-experiments.txt  # free local embeddings (large: includes PyTorch)
cp .env.example .env                     # set OPENAI_API_KEY=...
set -a; source .env; set +a
```

On Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-experiments.txt
$env:OPENAI_API_KEY = "your-key"
```

`OPENAI_API_KEY` is needed only for live LLM evaluation or OpenAI embeddings;
tests, local embeddings, and the sklearn baseline do not use it.

Embedding providers (`EMBEDDING_PROVIDER`):

| Provider | Used for | Dev recall@5 | Dev MRR |
|---|---|---:|---:|
| `local` (default) | Development; free, downloads the model on first use | 0.963 | 1.000 |
| `openai` | Docker and deployment; keeps the image small | 0.879 | 1.000 |
| `fake` | Tests only; the API refuses it unless `ALLOW_FAKE_EMBEDDINGS=true` | 0.146 | 0.202 |

These scores are optimistic. The articles were written with the evaluation
questions in view, some headings closely match them, and the 60 dev queries are
built from only 32 base questions. The retrieval holdout uses the same base
questions, so it is not an independent check of these articles either.

Each model gets its own Qdrant collection, so vectors from two models never mix.

## Run (end-to-end)

```bash
# 1) Offline checks
python -m pytest -q

# 2) (Optional) regenerate expanded synthetic train/test data
python scripts/generate_large_dataset.py

# 3) LLM evaluation (paid; every run needs an explicit cost guard)
python -m src.evaluate --split dev --limit 4 --max-cost-usd 1
python -m src.evaluate --split dev --max-cost-usd 1

# 4) Scikit-learn baseline (local, no API/cost), predicts issue_type & product_area
python -m src.baseline                        # train->test, -> reports/baseline_test_report.json
python -m src.baseline --train-split dev --test-split holdout  # illustrative small-data compare
python -m src.baseline --llm-report reports/test_report.json   # delta vs LLM on test split

# 5) Generate the new synthetic KB and retrieval datasets (creates files once)
python -m scripts.generate_kb

# 6) Index the KB with the configured embeddings (no API calls with `local`)
python -m scripts.index_kb

# 7) Compare retrieval configurations offline; API-backed options are skipped without a key
python -m src.evaluate_rag --split dev --max-cost-usd 1

# 8) Optional answer drafting and LLM groundedness judge (uses API; max-cost guarded)
python -m src.evaluate_rag --split dev --answers --judge --max-cost-usd 1
python -m scripts.judge_agreement --input data/judge_sample.csv

# 9) Offline screenshot extractor evaluation
python -m src.evaluate_screenshots --provider fake
```

`src.evaluate` options: `--model gpt-6-luna` (default), `--output <path>`. Pricing is set in `src/config.py` for the default model (update it when changing models). Reports are printed and saved as JSON.

## Demo page

Type a ticket, or pick an example, and see every step of the pipeline. With
`OPENAI_API_KEY` set in `.env`:

```bash
python -m scripts.index_kb      # once, and again after changing the articles
python -m uvicorn api.main:app --env-file .env
```

Then open <http://127.0.0.1:8000>. Each normal ticket makes a few paid model
calls, costing a small fraction of a cent. The outage example sends a real alert
if a webhook is configured. The page is for local use: before putting it online,
set `API_KEY` and add rate limiting.

![Demo page with a German ticket and the approved reply](docs/screenshots/demo-page.png)

## API and container

The FastAPI app exposes `GET /health`, `POST /triage`, and `POST /answer`.
Requests require `id`, `subject`, and `body`; unknown fields are rejected.
If LLM extraction fails on an escalated ticket, `/triage` still returns 200 with
the on-call routing and null extracted fields; other tickets return an error.

Both POST routes accept an optional `image_base64` PNG or JPEG screenshot, up to
`MAX_IMAGE_BYTES`. It is read by the vision model as untrusted evidence, kept on
disk only for the request, and never affects routing. An invalid image returns
422, except on an escalated ticket, where it is ignored.

When a safety rule matches, the API posts an on-call alert to Slack before any
model call. Set `SLACK_WEBHOOK_URL` to a Slack incoming webhook to enable it. The
message holds only the rule and ticket ID, never customer text. `alert_status`
in the response is `sent`, `already_sent` (same ticket within an hour, tracked in
memory), `failed`, `not_configured`, or `not_needed`. A failed alert is retried
once and logged as an error, but there is no second channel.

Discord also works: create a channel webhook and add `/slack` to the end of its
URL. This alert came from a test ticket sent through the API:

![On-call alert in Discord for a service-wide outage](docs/screenshots/discord-alert.png)

If the main model (`gpt-6-luna`) times out, is unreachable, or is retired, or
returns an invalid response, the next model in `CHAT_FALLBACK_MODELS`
(`gpt-5.4-mini`) takes over. Both are from OpenAI, so this does not cover a full
provider outage. Vision has no backup model yet.

`API_KEY` optionally protects both POST routes with an `X-API-Key` header,
and `MAX_REQUEST_BYTES` limits request bodies. Invalid `Content-Length` values
are rejected, and malformed model responses or negative retry settings fail
explicitly. The default triage and answer providers use OpenAI, so set
`OPENAI_API_KEY` before calling those routes.

Build the local vector index before using `/answer`, with the same embedding
provider and dimensions configured for the API:

```bash
python -m scripts.index_kb
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

For Docker Compose, first create `.env` from `.env.example`, then index into
the persistent Compose volume and start the API:

```bash
docker compose run --rm api python -m scripts.index_kb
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
[docs/DEPLOY.md](docs/DEPLOY.md). No deployment is configured.
For clone/setup commands and local operating steps, see
[docs/RUNBOOK.md](docs/RUNBOOK.md); interview notes are in
[docs/INTERVIEW_QA.md](docs/INTERVIEW_QA.md).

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
| `screenshot_gold` | 12 | Synthetic dialog text-extraction mechanics only |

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

Results for `gpt-6-luna`, run on 2026-12-23:

| Field | Dev 40 (tuned on) | Holdout 16 (locked) | Test 80 (locked, template-based) |
|---|---:|---:|---:|
| Language | 100.0% | 100.0% | 100.0% |
| Issue type | 100.0% | 100.0% | 100.0% |
| Priority | 100.0% | 100.0% | 100.0% |
| Product area | 100.0% | 100.0% | 100.0% |
| Escalation | 100.0% | 100.0% | 100.0% |
| 95% interval per field | 91.2-100% | 80.6-100% | 95.4-100% |

- **What 100% means here:** the tickets are synthetic, short, and written to follow the policy, so they are easier than real support mail. Do not read this as 100% accuracy on real tickets.
- **Before tuning:** the first dev run scored 95.0% on issue type (38/40) and 92.5% on priority (37/40). Three tickets exposed two gaps in `data/triage_policy.md`: "it is not an outage" reports that still describe a fault, and whether one customer's blocked users count as many. After clarifying both rules, two dev runs scored 100%.
- **Locked splits:** holdout and test were each run once with the final prompt, and nothing was changed afterwards. The holdout had also been scored once with an earlier model.
- **Rules changed after the locked runs:** repeated runs showed that two labels varied for the same ticket: `login` or `other` for a forgotten password, and `api` or `authentication` for a publicly leaked password. Both rules in `data/triage_policy.md` are now explicit. Three further dev runs scored 100%, and 20 repeats of the leaked-password ticket all agreed. Holdout and test were not rerun, so their scores above belong to the previous rules.
- **One run is not proof:** model labels can differ between runs, so a single 100% can hide an unstable ticket.
- **Dev label correction:** t06 (a whole team unable to sign in) was labeled `login`/`authentication`, contradicting the policy's scope rule. The gold label is now `bug`/`web_app`.
- **Cost and speed:** about $0.0002 and 1.3 seconds per ticket. The full 80-ticket test cost $0.018.
- **Interpretation:** deterministic escalation stayed 100% (safety layer works independently of the LLM). Dev is in-sample and was improved through iteration/taxonomy clarification (earlier runs were lower before fixing ambiguities like how-to-vs-billing intent and multi-user access incidents vs login); holdout reflects the clarified policy on untouched data. Treat results as local runs, not benchmarks.

## Scikit-learn baseline

- **What:** `TfidfVectorizer(analyzer="char_wb", ngram_range=(1,2)) + LogisticRegression(max_iter=1000, class_weight="balanced", random_state=0)` predicting `issue_type` and `product_area`, evaluated side-by-side (accuracy, macro/weighted F1, per-class precision/recall, confusion matrix, inference time). **Not** wired into `src/triage.py` and no API cost.
- **Current results (regenerated, disjoint train/test templates):** train 360 -> test 80 gives **issue_type 83.8% (67/80, macro F1 0.827)** and **product_area 80.0% (64/80, macro F1 0.747)** at ~0.2 ms/ticket. Dev 40 -> holdout 16 (small/imbalanced, illustrative): issue_type 43.8% (macro F1 0.350) and product_area 50.0% (macro F1 0.430) vs LLM holdout 100%.
- **Caveat:** train/test are synthetic and template-structured (now without template leakage), so scores do not represent real-ticket performance and labels are not human-reviewed. The dev/holdout comparison is limited by data size/coverage. A strong “LLM vs supervised” claim needs a few hundred real, reviewed tickets and a fresh untouched test set.

## Design decisions & limitations

- **Safety first:** escalation/routing is deterministic, tested, and non-overridable; escalated tickets bypass retrieval and answer generation.
- **Grounding boundary:** answer output is schema-checked, citations must reference retrieved articles, and persistent validation failures return an empty draft with insufficient context.
- **Fictional knowledge base:** the 32 articles describe an invented product and have not been checked by native speakers. In a real-model check of 12 newly worded questions, the 10 covered by the articles got an approved reply and the 2 not covered got none. That is a smoke test, not a benchmark.
- **Robust input handling:** quoted/forwarded history removed; negated/resolved and single-customer cases suppressed to reduce false escalations (regex can still miss paraphrases or over-trigger).
- **Strict contract:** JSON Schema boundary + bounded validation retries with token accounting; policy lives in data.
- **Limits:** summaries are unscored; citation membership is not factual entailment; fake embeddings test plumbing rather than retrieval quality; screenshot fixtures are synthetic; local cache/Qdrant need a single instance; no real PII or traffic was used.
