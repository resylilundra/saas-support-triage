# Walkthrough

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
