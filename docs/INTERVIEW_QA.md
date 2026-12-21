# Interview Q&A

## RAG

**How is an answer grounded?** Retrieved article IDs constrain citations and
schema validation fails closed when context is insufficient. Citation membership
does not prove semantic entailment, so optional human/LLM judging is separate.

**Why separate multilingual retrieval metrics?** Same-language and cross-language
retrieval expose whether a system only matches language or actually bridges it.

## Reliability And Safety

**Why deterministic escalation first?** Routing safety is policy code, not a
probabilistic model decision. Escalated tickets bypass extraction, retrieval, and
drafting.

**How are provider failures handled?** Transient failures get a bounded retry,
then configured model fallback. Cache hits have zero current-run API cost.

## Deployment

**Why one Render instance?** Embedded Qdrant needs a single owner for its local
disk. Horizontal scale requires a remote vector-store adapter.

**What changes for production?** Reviewed real data, authz, rate limits,
observability, privacy controls, remote storage, and load testing.
