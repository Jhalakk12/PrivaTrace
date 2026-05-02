# PrivaTrace — Deployment Guide

## Prerequisites

| Requirement | Minimum | Notes |
|---|---|---|
| Docker Desktop (Windows) | 4.x | Or Podman with a running Linux VM |
| Docker Compose | v2 standalone (`docker-compose.exe`) or plugin | Detected automatically |
| RAM | 4 GB free | Ollama LLM needs headroom |
| AWS account | Optional | Only needed for S3 cloud ingest |

---

## Quick Start (full stack)

```bat
cd PrivaTrace
scripts\all.bat
```

This detects the available container engine, sets the correct build flags, and runs `docker-compose up -d --build` for all four services.

| Service | Container name | Local port |
|---|---|---|
| FastAPI backend | `privatrace-backend` | `8001` |
| React frontend | `privatrace-frontend` | `3000` |
| Redis | `privatrace-redis` | `6379` |
| Ollama LLM | `privatrace-ollama` | `11434` |
| LocalStack | `privatrace-localstack` | `4566` |

Open **http://localhost:3000** once all containers are healthy.

---

## Environment Variables

Copy `.env.example` to `.env` and fill in your values before the first build:

```bat
copy .env.example .env
```

| Variable | Required | Default | Description |
|---|---|---|---|
| `AWS_ACCESS_KEY` | S3 only | — | IAM key with S3 read/write |
| `AWS_SECRET_KEY` | S3 only | — | IAM secret |
| `AWS_REGION` | S3 only | `us-east-1` | S3 bucket region |
| `AWS_S3_BUCKET` | S3 only | — | Bucket name (no `s3://` prefix) |
| `OLLAMA_URL` | No | `http://ollama:11434` | Change to `http://host.docker.internal:11434` if Ollama runs on the host |
| `OLLAMA_MODEL` | No | `qwen2.5:1.5b` | Any model pulled into Ollama |
| `RED_PREFIX` | No | `redacted_` | Prefix added to redacted S3 keys |

---

## Rebuild a Single Service

```bat
scripts\backend.bat
scripts\frontend.bat
```

Or directly:

```bat
docker-compose up -d --build backend
docker-compose up -d --build frontend
```

---

## Pulling the Ollama Model

The `ollama` container starts empty. Pull the model once after first boot:

```bat
docker exec -it privatrace-ollama ollama pull qwen2.5:1.5b
```

The model is stored in the `ollama_data` named volume and persists across restarts.

---

## Build Performance Notes

- The backend image downloads **spaCy `en_core_web_sm`** (~12 MB) during build. This is baked into the image layer and cached on subsequent builds.
- BuildKit is disabled (`DOCKER_BUILDKIT=0`) to avoid cgroup permission errors on Windows with the classic Docker Desktop backend.
- After a rebuild, dangling image layers accumulate. Clean them manually:

  ```bat
  docker-compose down --rmi local
  ```
  or via Docker Desktop → **Images** → **Clean up**.

---

## Stopping the Stack

```bat
docker-compose down
```

Add `-v` to also remove the Ollama model volume (forces re-pull on next start):

```bat
docker-compose down -v
```

---

## Running Tests After Deployment

```bat
REM API smoke tests (requires stack running)
scripts\test-live-api.bat

REM UI end-to-end tests (requires stack + browser)
scripts\test-ui-e2e.bat

REM Build + all tests in one command
scripts\all-test.bat
```

See [TESTING.md](TESTING.md) for full test coverage details.

---

## Cloud (AWS) Deployment Notes

The `cloud/` directory contains cloud-init bootstrap scripts:

| File | Purpose |
|---|---|
| `cloud/cloud_init.sh` | Ubuntu VM bootstrap (Docker, compose, env wiring) |
| `cloud/arm_cloud_init.sh` | Same for ARM64 instances (Graviton) |
| `cloud/lambda_function.py` | S3-event Lambda for serverless PII pipeline (future) |

For a basic EC2 deployment:

1. Launch an Ubuntu 22.04 instance (t3.medium or larger).
2. Paste `cloud/cloud_init.sh` as the user-data script.
3. Open security group ports: `3000` (frontend), `8001` (backend API).
4. Set env vars via SSM Parameter Store or instance user-data.
