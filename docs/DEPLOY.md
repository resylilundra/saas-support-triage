# Render Deployment Preparation

This is deployment preparation only. It does not create a Render account,
service, disk, credentials, DNS record, or live demo.

Render was selected because its Docker web service and persistent disk map
directly onto the existing container and local Qdrant path. The free tier is
appropriate for a portfolio demonstration, not reliable public availability.

## Deploy

1. Create a Render account and connect the repository.
2. Create a Blueprint from `render.yaml`, or create a Docker web service with
   the same settings.
3. In Render's secret settings, replace `OPENAI_API_KEY` and the generated
   `API_KEY`; never put them in `render.yaml` or Git.
4. Attach the 1 GB disk at `/var/data`. Embedded Qdrant requires one API
   instance; do not scale this service horizontally.
5. Run an indexing job against the mounted path before enabling `/answer`:
   `python -m scripts.index_kb --provider openai --max-cost-usd <approved-cap>`.
   The selected embedding model and dimensions must match the API settings.
6. Confirm `GET /health` returns `{"status":"ok"}`, then make an authenticated
   small request to `/triage` using `X-API-Key`.

## Environment Variables

`OPENAI_API_KEY`, `API_KEY`, `TRIAGE_CHAT_MODEL`, `CHAT_FALLBACK_MODELS`,
`EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_VECTOR_SIZE`,
`QDRANT_PATH`, `LLM_CACHE_PATH`, and `MAX_REQUEST_BYTES` are used by the
service. `.env.example` contains every non-secret setting and its local default.

## Cost And Abuse Controls

Keep `API_KEY` enabled, set `MAX_REQUEST_BYTES`, and place the service behind a
gateway rate limit before public sharing. Render's public endpoint does not
replace application-level authentication, authorization, monitoring, or spend
limits. Set provider-side spending caps and review current model pricing before
any real evaluation or index build.

## Persistent Data And Limits

The attached disk preserves Qdrant and the SQLite response cache across
restarts. A free-tier disk and service can sleep or be unavailable, so do not
describe this configuration as production. The project uses synthetic data and
has not been exercised with real PII or traffic.
