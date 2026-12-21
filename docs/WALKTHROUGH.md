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
