# Walkthrough

## Task 6 follow-up: reliability hardening

### What was built

`src/reliability.py` adds a SQLite response cache, bounded retry with jitter for
transient provider failures, and ordered model fallback. `src/batch.py` provides
an async semaphore-limited runner that preserves input order and isolates a
single failed item. The default triage, answer, and judge extractors now use the
configured model chain while injected test doubles continue to work unchanged.

### Files changed

`src/reliability.py`, `src/batch.py`, `src/llm_client.py`, `src/triage.py`,
`src/rag/answer.py`, `src/rag/judge.py`, `src/config.py`, `.env.example`, and
`tests/test_reliability.py`.

### Design decisions

The cache key includes the model, prompt version, ticket fields, and validation
feedback, so a prompt or correction change cannot reuse an incompatible answer.
Cache hits report zero tokens, which keeps cost accounting honest. Fallback is
limited to transport-style failures; a malformed successful response remains a
validation failure rather than silently changing model behavior.

The batch runner is deliberately generic. It keeps concurrency and failure
isolation testable without turning the synchronous API routes into background
workers.

### Trade-offs and limitations

The cache is local SQLite and suitable for a single-process development setup,
not distributed cache invalidation. Model attempts are bounded by both a per-
model count and total elapsed time, but provider-side billing remains the source
of truth.

### Interview questions

1. Why include validation feedback in a cache key? It changes the prompt and can
   change a valid answer, so omitting it could replay the wrong response.
2. Why not fall back after every error? A schema or contract error is usually a
   programming or prompt problem; hiding it behind another model makes it harder
   to diagnose.
3. Why return per-item batch errors? One malformed ticket should not discard the
   successfully processed tickets in the same request.

### Task 6 completion

The live triage evaluation now accepts `--concurrency` and `--max-cost-usd`.
It estimates the maximum retry-and-fallback cost before making a paid request,
then runs independent tickets through the bounded batch runner. `make_embedder`
centralizes embedding-provider selection, while API request logs contain only a
ticket hash and length. `JsonFormatter` provides a JSON-lines formatter for the
application logging configuration.

The estimate intentionally over-approximates byte length as tokens. This can
reject a safe run, but cannot understate the configured retry/fallback budget.
Provider invoices remain authoritative.

## Task 7: Screenshot triage

`src/vision.py` defines an injectable vision interface with offline fake and
OpenAI implementations. It validates exactly `visible_error_text`, `ui_area`,
and `readable`; image text is serialized into an explicitly untrusted prompt
section and used as retrieval context only after deterministic escalation.

`scripts/generate_screenshots.py` creates twelve synthetic error dialogs and
`data/screenshot_gold.jsonl`. These labels are synthetic, author-unreviewed,
and only test text-extraction mechanics. `python -m src.evaluate_screenshots`
prints the fake or live extractor match count without writing a claim to docs.

The API intentionally does not accept arbitrary filesystem paths. A future API
should accept bounded image uploads or object-store references rather than let
remote callers request local files.

## Task 8: Deployment preparation

`render.yaml` and `docs/DEPLOY.md` prepare a single-instance Render deployment
with a persistent disk for embedded Qdrant and the SQLite cache. Render was
chosen because it can deploy the existing Docker image without adding a platform
SDK or separate infrastructure code.

The configuration deliberately has no deployed URL or secrets. Embedded Qdrant
cannot be shared safely by multiple replicas, and the free tier is a portfolio
demo option rather than a production claim. The API key, request-size cap, and
external rate limit are required abuse controls before public sharing.

## Task 0: Hygiene and statistical rigor

**What was built**

- Added SHA-256 locking for frozen holdout, test, and train data and a pytest
  guard that fails when a locked file changes.
- Added Wilson 95% confidence intervals to LLM field accuracies and baseline
  test accuracies.

**Files changed**

- `data/SPLITS.lock`
- `src/evaluate.py`
- `src/baseline.py`
- `tests/test_evaluate.py`
- `tests/test_baseline.py`
- `tests/test_frozen_splits.py`
- `README.md`
- `docs/PROGRESS.md`

**Key design decisions**

- Wilson intervals are used for binomial proportions because they remain
  reliable near zero and one, unlike a normal approximation.
- The lock file stores only repository-relative paths and SHA-256 digests so
  accidental data changes fail locally before evaluation.

**Trade-offs and known limitations**

- The interval is a marginal confidence interval for an aggregate accuracy,
  not a correction for multiple fields or correlated tickets.
- Existing synthetic datasets may have template structure that overstates
  real-world generalization.

**Likely interview questions**

1. **Why Wilson instead of a normal interval?** It handles small samples and
   endpoints more robustly.
2. **Why lock frozen splits?** Hashes detect accidental modification and force
   explicit decisions before reusing evaluation data.
3. **Why also lock train data?** It prevents silent training-data changes from
   making baseline comparisons incomparable.

## Task 1: Knowledge base and RAG evaluation data

**What was built**

- Added 32 multilingual synthetic help-center articles covering eight triage
  topics, with a topic ID, locale, title, and schema-checked article body.
- Added balanced development and frozen holdout retrieval query sets. Each
  query points to the four language variants for its topic and names its
  same-language article explicitly.
- Added 40 intentionally messy synthetic tickets with existing-format
  classification labels. The file header explicitly warns that these labels
  are author-unreviewed and need manual review before reporting.
- Added a deterministic generator that refuses to replace pre-existing
  generated content with different bytes, plus JSON Schemas and offline tests.

**Files changed**

- `scripts/generate_kb.py`
- `data/kb/*.json`, `data/kb/article.schema.json`
- `data/kb_eval.schema.json`
- `data/kb_eval_dev.jsonl`, `data/kb_eval_holdout.jsonl`
- `data/hard_ticket.schema.json`, `data/hard_tickets.jsonl`
- `data/SPLITS.lock`
- `tests/test_kb_data.py`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Key design decisions**

- Retrieval relevance is topic-based: all four localized articles are relevant,
  while an explicit same-language ID supports separate cross-lingual analysis.
  The holdout is recorded in the existing lock file so future data changes are
  detectable.
- The generator is deterministic and write-once. It can be rerun to reproduce
  identical files, but will report an error rather than silently overwrite any
  changed or newly authored dataset.
- Hard-ticket labels stay in the repository's existing label vocabulary, but
  the metadata record clearly distinguishes them as unreviewed rather than
  implying human validation.

**Trade-offs and known limitations**

- Articles use reusable localized guidance with topic-specific terminology;
  they are synthetic documentation, not reviewed product instructions.
- The query sets are balanced but small and synthetic, so retrieval results
  will not establish real-customer multilingual performance.
- Hard-ticket gold labels are preliminary and must be reviewed by the author
  before being used for reported evaluation.

**Likely interview questions**

1. **Why does a query have four relevant article IDs?** The experiment measures
   whether retrieval finds the correct topic across languages, not only exact
   language matching.
2. **Why preserve a same-language article ID separately?** It enables direct
   comparison of same-language and cross-language retrieval without changing
   the relevance definition.
3. **Why is the hard-ticket label set marked unreviewed?** Synthetic labels
   have not been independently validated, so reporting them as gold truth
   would overstate their reliability.

## Task 2: RAG core

**What was built**

- Added fixed-size overlapping and Markdown-heading chunkers with deterministic
  UUID chunk IDs and article/language/topic/position metadata.
- Added fake, OpenAI, and lazy optional sentence-transformers embedder adapters.
  Embedding batches report token counts and estimated cost.
- Added a small vector-store protocol and Qdrant local-mode implementation with
  optional language filtering, plus article-deduplicated retrieval.
- Added an offline KB indexing CLI; the default provider is deterministic and
  cost-free, while OpenAI indexing checks a conservative byte-based cost bound
  before making requests.

**Files changed**

- `src/config.py`
- `src/rag/__init__.py`
- `src/rag/chunk.py`
- `src/rag/embed.py`
- `src/rag/store.py`
- `src/rag/retrieve.py`
- `scripts/index_kb.py`
- `tests/test_rag_core.py`
- `requirements.txt`
- `requirements-experiments.txt`
- `.env.example`
- `.gitignore`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Key design decisions**

- Chunk IDs are deterministic UUIDs derived from article identity, position,
  strategy, and text, satisfying Qdrant's ID contract while making repeated
  indexing idempotent.
- `VectorStore` is intentionally narrow: upsert chunks and search vectors.
  Retrieval takes care of embedding and deduplicating results by article, so a
  different store can be added without changing the answer pipeline.
- `sentence-transformers` is an optional dependency, isolated in
  `requirements-experiments.txt` because it brings heavy ML dependencies. The
  adapter imports it only when the local provider is actually used.

**Trade-offs and known limitations**

- The fake embedder is reproducible but not semantic; it validates plumbing,
  filters, and persistence behavior, not retrieval quality.
- Local embedding token counts are word-based estimates, and only paid provider
  usage has provider-reported token counts.
- OpenAI embedding prices are configurable estimates; verify the provider's
  current pricing before reporting costs.

**Likely interview questions**

1. **Why separate chunking from retrieval?** Chunk strategies can be compared
   independently, while retrieval/store APIs remain stable.
2. **Why use a fake embedder?** It makes tests deterministic and network-free
   while exercising the same indexing and search path.
3. **Why keep Qdrant local?** It provides realistic vector search behavior
   without requiring a separately managed server for a portfolio demo.

## Task 3: Grounded answer drafting

**What was built**

- Added a strict answer schema and a grounded answer generator using the
  existing injectable extraction interface and bounded validation retries.
- Added a programmatic citation check and a fail-closed result that returns an
  empty draft with `insufficient_context=true` after persistent failure.
- Added an escalation-first answer pipeline. Escalated tickets return routing
  data without calling extraction, retrieval, or answer generation.
- Delimited ticket and retrieval data in the prompt, escaped delimiter
  characters inside serialized data, and instructed the model not to follow
  instructions found in either source.

**Files changed**

- `data/answer_schema.json`
- `src/llm_client.py`
- `src/rag/answer.py`
- `tests/test_llm_client.py`
- `tests/test_rag_answer.py`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Key design decisions**

- Escalation detection runs before any model or retriever call. This keeps the
  routing invariant independent from both classification and answer quality,
  and intentionally omits an LLM-generated triage object on the incident path.
- Citations are validated against the set of retrieved article IDs in ordinary
  Python after JSON Schema validation. This is a deterministic constraint that
  does not depend on the model's claim that a citation is valid.
- Ticket and passage objects are JSON-serialized inside explicit untrusted
  sections, with angle brackets escaped so their contents cannot create a
  literal closing delimiter.

**Trade-offs and known limitations**

- A fail-closed answer leaves the response empty and requires a human or
  separate fallback workflow; it does not invent generic troubleshooting text.
- The model can still produce inaccurate prose despite valid citations; the
  citation subset check proves membership, not entailment.
- The pipeline has not yet been exposed through an API; that work is in Task 5.

**Likely interview questions**

1. **Why check citations in code instead of trusting the model?** Membership
   is easy to verify exactly, so invalid references can be rejected without a
   second probabilistic judgment.
2. **Why bypass all LLM calls for escalated tickets?** It avoids exposing
   incident content to answer generation and prevents an automated draft from
   distracting from human response.
3. **What does delimiter escaping accomplish?** It prevents ticket/article
   strings from inserting the exact prompt boundary tokens, while the system
   prompt still treats all enclosed text as untrusted.

## Task 4: RAG evaluation

**What was built**

- Added recall@1/3/5 with Wilson intervals, MRR, language breakdowns, and
  same-language versus cross-language retrieval metrics.
- Added p50/p95 query latency and embedding token/cost reporting, plus
  configuration comparisons across chunk sizes and available embedding models.
- Added a conservative preflight `--max-cost-usd` guard for optional paid
  embeddings, answer generation, and judging. Unavailable providers are listed
  with skip reasons.
- Added optional groundedness judging with JSON Schema validation and bounded
  retries, a 20-query human-labeling CSV with empty human labels, and a
  human-vs-judge accuracy/Cohen's kappa command.
- Added a one-run holdout marker; repeats require explicit `--allow-rerun` and
  emit a warning that the split is burned.

**Files changed**

- `src/evaluate_rag.py`
- `src/rag/judge.py`
- `src/rag/answer.py`
- `src/config.py`
- `src/llm_client.py`
- `data/judge_schema.json`
- `data/judge_sample.csv`
- `scripts/judge_agreement.py`
- `tests/test_evaluate_rag.py`
- `tests/test_rag_answer.py`
- `.env.example`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Key design decisions**

- Recall is measured over relevant article IDs, while Wilson intervals are
  calculated over the corresponding binary retrieved/not-retrieved outcomes.
  MRR remains a per-query ranking measure and is not given a binomial interval.
- A query's exact same-language article is evaluated separately from the other
  three relevant language variants, so multilingual retrieval does not hide a
  failure to retrieve the user's own language.
- The holdout marker is a runtime artifact under ignored `reports/`; the
  immutable evaluation data and its hash remain versioned separately.

**Trade-offs and known limitations**

- Wilson intervals treat individual article hits as Bernoulli observations;
  relevance outcomes within one query are correlated, so intervals are
  descriptive rather than a full clustered uncertainty analysis.
- The preflight estimate uses UTF-8 byte lengths as a conservative token upper
  bound and configured prices; verify current provider pricing before relying
  on the estimated API cost.
- Citation validity verifies only that cited IDs were retrieved. It does not
  establish that answer claims are entailed by the cited text.
- Human agreement is unavailable until judge predictions exist and the author
  fills the `human_label` column.

**Likely interview questions**

1. **Why distinguish same-language and cross-language retrieval?** Overall
   recall can conceal whether the system finds a localized article versus
   relying on cross-lingual matches.
2. **Why apply Wilson intervals to recall?** Each relevant article retrieval is
   a binary outcome; Wilson intervals are more stable than a normal interval
   for small samples.
3. **Why lock holdout usage at runtime?** It makes repeated inspection
   intentional and visible, preventing accidental tuning while preserving an
   explicit override for controlled diagnostics.

## Task 5: API, Docker, and CI

**What was built**

- Added typed FastAPI `GET /health`, `POST /triage`, and `POST /answer` routes
  with dependency injection for offline tests.
- Added optional API-key protection, a configurable request-size limit,
  request/response validation, and explicit upstream-failure HTTP responses.
- Added a non-root Python container, a Compose service with persistent local
  Qdrant storage, and offline CI for Ruff, pytest, and image building.

**Files changed**

- `api/main.py`
- `tests/test_api.py`
- `src/config.py`
- `src/rag/store.py`
- `Dockerfile`
- `docker-compose.yml`
- `.dockerignore`
- `.github/workflows/ci.yml`
- `requirements.txt`
- `.env.example`
- `README.md`
- `docs/PROGRESS.md`
- `tests/test_rag_core.py`

**Key design decisions**

- `create_app` accepts injected triage, retrieval, and answer components, so
  route tests do not require credentials, network access, or a vector database.
- Routing and answer behavior reuse the existing application pipeline rather
  than duplicating business logic in the HTTP layer.
- The local vector index is built explicitly before serving answers. Compose
  shares its persistent volume with the index command and API container.
- CI validates lint and tests before building a container; it does not deploy.

**Trade-offs and known limitations**

- The optional API key is a simple shared-secret control, not a replacement
  for production identity, authorization, TLS termination, or rate limiting.
- The default application uses OpenAI for triage/answer generation, while the
  default embedding provider is local (OpenAI in Docker); configure and index with a matching
  real embedding provider before relying on retrieval quality.
- The container build was not locally verified because the Docker daemon was
  unavailable; CI is configured to perform that build on GitHub Actions.

**Likely interview questions**

1. **Why inject dependencies into the app factory?** It isolates route
   behavior for deterministic tests and supports swapping providers without
   changing HTTP contracts.
2. **Why require explicit indexing?** Index construction is a separate
   operational step, and an explicit command avoids startup-time network,
   cost, and latency surprises.
3. **What does the request-size limit protect against?** It bounds application
   request payload size; a production deployment should also enforce limits at
   its reverse proxy or gateway.

## Task 6: Reliability and input hardening

**What was built**

- Made API request-length parsing reject malformed values explicitly and used
  byte-based constant-time API-key comparison.
- Preserved explicitly injected API components even if a component is falsey,
  rather than silently replacing it with a default.
- Added constructor validation for negative triage retry counts and explicit
  validation for empty or structurally incomplete model responses.
- Added offline tests for those input and dependency-injection edge cases.

**Files changed**

- `api/main.py`
- `src/llm_client.py`
- `src/triage.py`
- `tests/test_api.py`
- `tests/test_llm_client.py`
- `tests/test_triage.py`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Key design decisions**

- Invalid HTTP framing metadata is rejected as a client error instead of
  surfacing as an internal exception.
- Model-response shape errors are raised as explicit `ValueError`s and flow
  through the existing API error response instead of triggering an indexing
  or attribute error.
- Validation logic stays narrow and deterministic; this does not add provider
  retries or conceal upstream errors.

**Trade-offs and known limitations**

- The application checks request body size after reading it into memory. A
  production proxy or ASGI server should enforce streaming limits as well.
- The optional API key is not a full identity or rate-limiting system.
- No live provider calls were made; tests use injected offline clients.

**Likely interview questions**

1. **Why validate retry counts at construction?** It prevents invalid
   configurations from reaching an unreachable assertion during a request.
2. **Why validate the model response shape before indexing it?** Provider
   responses are external input, so incomplete data should produce a clear,
   controlled error rather than an accidental `IndexError`.
3. **Why mention a reverse-proxy limit if the app has one?** The current
   middleware bounds downstream processing but reads the body first; a
   streaming upstream cap also protects process memory.

## Task 7: Project screenshots

**What was captured**

- Added a full-page screenshot of the Swagger UI showing the API's health,
  triage, and answer endpoints.
- Added a screenshot of the live local `/health` response.
- Linked both images from the README for a quick visual walkthrough.

**Files changed**

- `docs/screenshots/api-swagger.png`
- `docs/screenshots/api-health.png`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Validation**

- Started the API locally and confirmed `GET /health` returned
  `{"status":"ok"}` before capturing the images.
- Screenshots were checked for legibility and saved in the repository.

## Task 8: Deployment preparation

**What was prepared**

- Added a deployment preflight guide covering secrets, gateway controls,
  health checks, embedding/index consistency, persistence, and privacy review.
- Added a container health check against the public `/health` endpoint.
- Documented that local embedded Qdrant storage is single-replica only and
  that the Compose file is for local demonstration, not production.

**Files changed**

- `Dockerfile`
- `docs/DEPLOYMENT.md`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Validation and limits**

- Deployment remains intentionally unperformed.
- Docker is installed, but the Docker Linux engine was unavailable locally, so
  image building could not be verified in this environment. CI is configured
  to build the image.

**Likely interview questions**

1. **Why document a single-replica limit?** The current store uses embedded
   local Qdrant files and is not designed for shared multi-process storage.
2. **Why add a container health check?** Orchestrators can distinguish a
   running process from an application that is not serving its health route.
3. **Why keep deployment outside this task?** A production deployment needs
   explicit platform, secrets, cost, privacy, and exposure approvals.

## Task 9: Optional extension

**What was built**

- Added an isolated CPU-only fine-tuning workflow under `experiments/`, with a
  pinned optional dependency file and dedicated README.
- Training positives are limited to same-language `kb_eval_dev` queries and
  confidently mapped examples from the classification `train` split.
- Added topic-balanced contrastive batches to reduce false in-batch negatives,
  off-the-shelf versus fine-tuned Recall@k/MRR comparison, and a final holdout
  command protected by the existing one-run RAG holdout marker.
- Added tests for the allowed-data pair construction and topic-balanced batch
  behavior.

**Status**

- One-epoch CPU training completed in 135.55 seconds; it used 229 of 306
  constructed pairs (60 dev and 246 train pairs were available).
- The frozen retrieval holdout was evaluated once at the end using the saved
  checkpoint. No tuning followed that result.
- Results and caveats are recorded in `experiments/README.md`.

**Files changed**

- `experiments/finetune_embeddings.py`
- `experiments/requirements-experiments.txt`
- `experiments/README.md`
- `experiments/__init__.py`
- `tests/test_embedding_finetune_experiment.py`
- `.github/workflows/ci.yml`
- `.gitignore`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

## Task 10: Runbook and interview preparation

**What was added**

- Added a Makefile for offline test/lint checks, fake KB indexing, dev RAG
  evaluation, and local API startup.
- Added Windows PowerShell and Linux/WSL clean-checkout setup instructions,
  offline operating steps, evaluation cautions, and troubleshooting notes.
- Added interview questions and concise explanations of system design,
  evaluation, safety, and production limitations.

**Files changed**

- `Makefile`
- `docs/RUNBOOK.md`
- `docs/INTERVIEW.md`
- `README.md`
- `docs/PROGRESS.md`
- `docs/WALKTHROUGH.md`

**Likely interview questions**

1. **Why include both Makefile targets and direct commands?** The direct
   commands work without GNU Make, while targets reduce repetitive local
   workflow steps.
2. **Why state that the remote clone may not include local commits?** No push
   was requested, so a GitHub clone necessarily reflects only published refs.
3. **Why keep this experiment out of the core dependency set?** Model training
   adds heavyweight packages and is not required for the application or its
   offline tests.
