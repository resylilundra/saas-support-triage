# Deployment preparation

This repository is prepared for a container-based deployment, but this
checklist is not a deployment. No cloud account, service, DNS, or external
infrastructure is configured by the project.

## Before any deployment

- Build and test the exact image to be released. CI runs Ruff, the offline
  pytest suite, and `docker build`.
- Provide `OPENAI_API_KEY` and a strong `API_KEY` through the platform's
  secret manager. Do not put credentials in the image, repository, or
  committed `.env` file. The API key is optional for local development but
  should be required at the public ingress.
- Set `MAX_REQUEST_BYTES` to a limit suitable for the ingress and configure
  request-size limits, TLS, authentication, and rate limiting at the gateway.
- Use an embedding provider and vector size consistent with the indexed KB.
  Build the index as a release/initialization step and persist its storage.
- Configure platform health checks to use `GET /health` on port `8000`.
  The Docker image includes a health check for this route.

## Important scaling and data limitations

- The current Qdrant integration is local embedded storage at `QDRANT_PATH`.
  Mount durable storage and run one API replica against that path. Do not
  share the embedded database across concurrent replicas; a remote Qdrant
  deployment requires a separately implemented and tested store adapter.
- The default embedding provider is `local`; the Docker image uses `openai` to
  stay small. The API refuses `fake`, which is for tests only, unless
  `ALLOW_FAKE_EMBEDDINGS=true`. Re-index after changing provider.
- Synthetic data and tests do not establish readiness for real customer
  content. Before handling real tickets, review privacy, retention, access,
  incident-response, and model-provider data handling requirements.
- The current API is not a complete production identity, authorization, or
  abuse-prevention layer. Keep it behind a trusted gateway until those controls
  are implemented.

## Local release checks

```bash
python -m ruff check src tests scripts api
python -m pytest -q
docker build -t saas-support-triage:local .
```

The local Compose file is for development and demonstration, not production
orchestration. Deployment must be explicitly reviewed and approved separately.
