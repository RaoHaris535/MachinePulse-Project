# 09 - First-Time Setup Guide

This guide is based on actual repo files (`README.md`, `pyproject.toml`, `docker-compose.yml`, `.env.example`, `dvc.yaml`).

## 1. Prerequisites

- **Git**
- **Python 3.11** (project requires `>=3.11,<3.13`)
- **uv** (Python package manager)
- **Docker + Docker Compose v2** (for full local stack / container run)
- **DagsHub access/token** only if you need to `dvc pull` private/remote artifacts or run remote MLflow tracking

## 2. Clone and enter repo

```bash
git clone https://github.com/RaoHaris535/MachinePulse-Project.git MachinePulse_Project
cd MachinePulse_Project
```

## 3. Create environment and install deps

```bash
uv python install 3.11
uv sync --group dev
```

Windows PowerShell (activate venv if needed):
```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:
```bash
source .venv/bin/activate
```

## 4. Create local env file

```bash
cp .env.example .env
```
Windows PowerShell alternative:
```powershell
Copy-Item .env.example .env
```

Edit `.env` only locally. Never commit secrets.

## 5. (Optional but needed for full reproduction) Configure DVC remote credentials

This is needed for `dvc pull` / `dvc push` when remote auth is required.

```bash
dagshub login
dvc remote modify --local origin access_key_id YOUR_DAGSHUB_TOKEN
dvc remote modify --local origin secret_access_key YOUR_DAGSHUB_TOKEN
```

Notes:
- `.dvc/config.local` is gitignored.
- Never put tokens in committed files.

## 6. Pull DVC-managed artifacts (data/models/reports)

```bash
dvc pull
```

What this does: downloads DVC-tracked artifacts from configured remote.
If this fails, check credentials, remote access, and DagsHub login.

## 7. Verify environment

```bash
python --version
python -c "import machinepulse; print(machinepulse.__version__)"
uv run pytest -q
```

Expected:
- Python 3.11.x
- prints `0.2.0` (package version)
- tests pass (currently 34 tests in this repo)

## 8. Run data/pipeline stages (optional, full ML reproduction)

### Individual stages
```bash
python -m machinepulse.data.ingest --config configs/data.yaml
python -m machinepulse.data.validate --config configs/data.yaml
python -m machinepulse.data.preprocess --config configs/preprocess.yaml
python -m machinepulse.data.sequences --config configs/preprocess.yaml
python -m machinepulse.models.baseline --config configs/models.yaml --tracking-config configs/tracking.yaml
python -m machinepulse.models.lstm_autoencoder --config configs/models.yaml --tracking-config configs/tracking.yaml
```

### Full DVC pipeline
```bash
dvc repro
```

Useful checks:
```bash
dvc dag
dvc status
dvc metrics show
```

Caution: full training/repro can be slow.

## 9. Run API locally (without Docker)

Requires model/scaler artifacts present (from `dvc pull` or prior pipeline run).

```bash
uv run uvicorn machinepulse.api.app:app --host 0.0.0.0 --port 8000
```

Test:
```bash
curl http://localhost:8000/health
```

PowerShell:
```powershell
Invoke-RestMethod http://localhost:8000/health
```

## 10. Run frontend locally (static)

```bash
cd frontend
python -m http.server 8080
```
Open: http://localhost:8080

`frontend/config.js` automatically uses `http://localhost:8000` on localhost.

## 11. Run full local stack with Docker (recommended)

From repo root (after artifacts are available; container can also restore from DVC remote if creds/env are set):
```bash
docker compose up --build
```

Services:
- Dashboard: http://localhost:8080
- API docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin / machinepulse for local dev only)

Stop:
```bash
docker compose stop
```

## 12. Quick smoke test

1. Open dashboard.
2. Confirm API status becomes online.
3. Load “Neutral” demo preset.
4. Click “Run live prediction”.
5. Confirm you see anomaly + failure results and no UI overflow.

## 13. Common troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `dvc pull` fails auth | missing DagsHub token/local remote creds | configure `.dvc/config.local` credentials |
| API `/health` unhealthy | model/scaler artifacts missing | run `dvc pull` or restore artifacts; check paths in `.env` |
| Frontend shows API unavailable | wrong API URL / backend not running / CORS | check API URL field, start backend, verify `ALLOWED_ORIGINS` |
| `uv` not found | uv not installed | install uv from Astral docs |
| Docker build fails | Docker not running / network issue | start Docker Desktop, retry |
| Render cold start slow | free tier sleeps | wait and retry `/health` |
| Push to git fails | auth/remote permission | check GitHub credentials/remote |

## 14. Safe commands before commit

```bash
uv run ruff check .
uv run pytest -q
node --check frontend/app.js
docker compose config --quiet
git diff --check
```
