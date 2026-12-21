# Local runbook

## Get a clean checkout

These commands clone the latest published repository revision. Commits that
have not been pushed to GitHub are not included in that remote clone.

### Windows PowerShell

```powershell
git clone https://github.com/resylilundra/saas-support-triage.git
Set-Location saas-support-triage
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Linux or WSL

```bash
git clone https://github.com/resylilundra/saas-support-triage.git
cd saas-support-triage
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The project is tested with Python 3.13. Offline tests do not require an
`.env` file or API key:

```bash
python -m ruff check src tests scripts api
python -m pytest -q
```

If GNU Make is installed, `make check` runs both. On Windows, use
`make PYTHON=python check` if the `python3` command is unavailable.

## Offline RAG/API walkthrough

1. Index the synthetic KB with the deterministic fake embedder:

   ```bash
   python -m scripts.index_kb --provider fake
   ```

2. Start the API:

   ```bash
   python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
   ```

3. Check `http://127.0.0.1:8000/health` and browse the OpenAPI page at
   `http://127.0.0.1:8000/docs`.

The fake embedder makes retrieval deterministic for demonstrations and tests;
it does not provide semantic search quality. To call triage or answer routes,
configure a valid `OPENAI_API_KEY`. For retrieval, select an embedding
provider in `.env`, index with that same provider/model/vector size, and
preserve the resulting Qdrant path. Never commit `.env` or paste secrets into
logs or issue reports.

## Evaluation and data handling

- `python -m src.evaluate --split dev --limit 4` is a small, API-backed smoke
  run. It incurs provider usage and requires `OPENAI_API_KEY`.
- `python -m src.baseline` runs the local scikit-learn baseline.
- `python -m src.evaluate_rag --split dev` runs development retrieval metrics.
- Do not tune against `holdout` or `test`; both classification and retrieval
  splits are frozen and checksummed. The retrieval holdout has an explicit
  one-run marker and rerunning requires `--allow-rerun`.
- The hard-ticket labels and judge sample require author review before any
  human-labeled accuracy or agreement claims.
- Reports and local vector data are generated artifacts; keep them out of
  source control unless a specific report is intentionally approved for
  publication.

For container release preparation and known deployment limits, see
[DEPLOYMENT.md](DEPLOYMENT.md).
