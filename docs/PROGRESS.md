# Progress

## Task 0: Hygiene and statistical rigor

- Status: DONE
- AUTHOR ACTION: run a cost-guarded live test evaluation only when ready to burn
  the frozen split; paste its JSON-derived result manually into the README.

## Task 1: Knowledge base and RAG evaluation data

- Status: DONE
- Exact next step: continue with Task 2 RAG implementation.

## Task 2: RAG core

- Status: DONE
- Exact next step: create branch `task-3-grounded-answer` and add schema-validated grounded answers with escalation-first routing.

## Task 3: Grounded answer drafting

- Status: DONE
- Exact next step: create branch `task-4-rag-evaluation` and implement RAG metrics, comparisons, judge sampling, and holdout safeguards.

## Task 4: RAG evaluation

- Status: DONE
- Exact next step: create branch `task-5-api-docker-ci` and implement the FastAPI endpoints, container setup, and offline CI.

## Task 5: API, Docker, and CI

- Status: DONE
- Exact next step: create branch `task-6-hardening` and implement the requested reliability and security hardening.

## Task 6: Reliability and input hardening

- Status: DONE
- Exact next step: create branch `task-7-screenshot-triage` and add vision extraction plus synthetic screenshot evaluation.

## Task 7: Screenshot triage

- Status: DONE
- Exact next step: continue with deployment preparation documentation only.

## Task 8: Deployment preparation

- Status: IN PROGRESS
- Exact next step: Task 10 final documentation verification; do not deploy.

## Task 9: Optional extension

- Status: DONE
- AUTHOR ACTION completed: one CPU fine-tuning run and one final retrieval holdout comparison; no tuning followed the holdout.

## Automatic quality control

- Status: DONE (`src/rag/quality.py`); checked with real models on four cases.
- KB articles rewritten with topic-specific steps (`scripts/kb_content.py`) and
  `kb_eval_dev` retrieval re-measured.
- Full triage evaluation run with `gpt-6-luna`; holdout and test used once.
- Exact next step: push to GitHub and check that CI passes.

## Task 10: Runbook and interview preparation

- Status: IN PROGRESS
- Exact next step: run full checks and then begin Part B gaps; do not push or deploy.
