# Interview preparation

## System design

**Why separate deterministic escalation from LLM extraction?**  
Critical routing is a policy decision that should not be overridden by
probabilistic output. The code checks escalation before answer extraction,
retrieval, or drafting, then records the reason and on-call flag.

**How is a grounded answer constrained?**  
The model receives delimited untrusted ticket and article data. Its response is
schema-validated, citations must be among retrieved article IDs, and persistent
validation failure returns an empty answer with `insufficient_context=true`.
Citation membership alone does not prove entailment.

**How would you scale the vector search service?**  
The current Qdrant client uses embedded local storage and is suited to a
single API replica with persistent storage. Multi-replica production use needs
a remote Qdrant store adapter, concurrency tests, and an operational backup
plan; the current local path must not be shared among replicas.

## Evaluation

**Why report Wilson confidence intervals?**  
They are more dependable than a normal approximation for small samples and
accuracies near zero or one. Current intervals are descriptive; they do not
adjust for correlated tickets or multiple simultaneous fields.

**How do you prevent evaluation leakage?**  
Frozen split files are hash-locked. Development data is for iteration, while
holdout and test are not used for tuning. Once results influence changes, that
split is considered burned and a fresh evaluation set is needed.

**What does multilingual retrieval measure?**  
The RAG evaluator reports recall and MRR overall and by language, and
distinguishes retrieval of same-language articles from cross-language
relevant articles. The datasets and fake embedder are synthetic, so they do
not demonstrate real-world multilingual performance.

## Reliability and safety

**What happens when the model returns invalid JSON?**  
Triage performs a bounded number of validation retries and reports token usage;
after the retry budget, the error is surfaced. Answer drafting fails closed
with no draft after persistent schema or citation validation failures.

**What happens when deterministic escalation fires?**  
The answer pipeline returns escalation metadata with no draft and makes no
extractor, retriever, or answerer calls.

**What would you change before production?**  
Use reviewed real-ticket labels and a fresh untouched test set; implement a
remote vector-store adapter; add production identity, authorization, rate
limits, TLS and streaming request limits at the gateway; define privacy,
retention, monitoring, incident-response, and rollback policies; then run a
separately approved deployment.

## Honest limitations to disclose

- The corpora and labels are synthetic; hard-ticket labels are unreviewed.
- The fake embedding provider tests plumbing, not semantic quality; local embeddings are the default.
- Summary quality is not scored by the supplied classification labels.
- Live model scores and cost are single-run results, not a production
  benchmark.
- The container build could not be run locally because the Docker daemon was
  unavailable; the configured CI job is intended to perform it.
