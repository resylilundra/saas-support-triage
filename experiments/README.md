# Optional multilingual embedding fine-tuning

This is an isolated experiment on synthetic Nimbus data. It fine-tunes
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` on positive
(ticket, relevant article) pairs and compares Recall@1/3/5 and MRR against the
off-the-shelf model.

## Data boundary

Training pairs use **only**:

- The 60 `kb_eval_dev` queries and their same-language relevant KB articles.
- The frozen `train_tickets`/`train_labels` split. A conservative mapping
  includes only label/topic combinations supported by the KB taxonomy and
  recognizable topic terms. Other train examples are skipped.

The experiment does not read classification `test`, classification `holdout`,
`kb_eval_holdout`, hard-ticket labels, or judge labels for training. Dev
metrics are in-sample because dev queries are also included in training; they
are diagnostic, not an unbiased generalization estimate.

## Install and run on CPU

From the repository root, install the optional dependencies into the active
environment:

```bash
python -m pip install -r experiments/requirements-experiments.txt
```

Train for one epoch and compare on dev:

```bash
python -m experiments.finetune_embeddings
```

The default model, tokenizer, checkpoint, and reports are written under
`experiments/output/` and are git-ignored. The implementation explicitly uses
CPU, one epoch by default, a fixed seed, and topic-balanced contrastive batches
to avoid placing two same-topic positives in one in-batch-negative set.

Only after reviewing the dev comparison, run the final holdout comparison using
the existing checkpoint without retraining:

```bash
python -m experiments.finetune_embeddings --evaluate-holdout-only
```

This follows the Task 4 `reports/.holdout_ran` one-run guard. Repeating the
holdout requires `--allow-rerun` and burns the split. Do not tune the training
approach based on the holdout result. A fresh run may instead combine training
and final evaluation with `--evaluate-holdout`, but it does not pause for a
manual review of dev metrics.

## Recorded run

The CPU run used one epoch and completed training in 135.55 seconds. It built
306 pairs (60 from dev and 246 from train); 229 examples were used in
topic-balanced batches. The same-language positive pair builder uses the
synthetic articles and the report marks dev results as in-sample.

| Split | Model | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---|---:|---:|---:|---:|
| Dev (in-sample) | Off-the-shelf | 17.50% | 33.75% | 42.92% | 0.7744 |
| Dev (in-sample) | Fine-tuned | 24.17% | 55.83% | 62.92% | 0.9833 |
| Holdout (one run) | Off-the-shelf | 17.71% | 33.33% | 43.75% | 0.7597 |
| Holdout (one run) | Fine-tuned | 23.96% | 56.25% | 63.54% | 0.9792 |

Recall denominator is the four relevant localized article IDs for each query,
as in Task 4. The holdout result is a single final diagnostic on a tiny
synthetic set; it is not evidence of production-quality retrieval or a basis
for further tuning.

## Limits

- The corpus and labels are synthetic, generated from templates, and small.
- The dev comparison is in-sample by construction.
- The train split has classification labels rather than KB topic labels; the
  experiment uses a conservative rule-based mapping and omits ambiguous rows.
- CPU training time and model-download time depend on the machine and network.
  The model is small enough for a one-epoch CPU experiment, but it is not a
  production embedding benchmark.
- Do not use any reported result to claim real-world retrieval quality.
