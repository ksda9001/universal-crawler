# Docker Packaging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Docker and Docker Compose support for running the Universal Crawler Web GUI without local Python setup.

**Architecture:** A single Python slim image installs the backend package and starts the FastAPI Web GUI with uvicorn on port 8787. Docker Compose maps host port 8787 and mounts `./downloads` into `/app/downloads` so crawl output persists outside the container.

**Tech Stack:** Dockerfile, Docker Compose, Python 3.11 slim runtime, uvicorn, pytest static packaging checks.

---

### Task 1: Docker Packaging Tests

**Files:**
- Create: `backend/tests/test_docker_packaging.py`

- [ ] Write tests that assert `Dockerfile`, `.dockerignore`, and `docker-compose.yml` exist and contain the required command, port, and volume settings.
- [ ] Run `backend/.venv/bin/python -m pytest backend/tests/test_docker_packaging.py -q` and confirm it fails before the Docker files exist.

### Task 2: Docker Files

**Files:**
- Create: `Dockerfile`
- Create: `.dockerignore`
- Create: `docker-compose.yml`

- [ ] Add a Python 3.11 slim Dockerfile that installs `backend` and starts uvicorn on `0.0.0.0:8787`.
- [ ] Add `.dockerignore` entries for `.git`, virtual environments, pytest caches, egg-info, build output, and crawl downloads.
- [ ] Add Compose service `universal-crawler` with port `8787:8787` and volume `./downloads:/app/downloads`.

### Task 3: Documentation and Verification

**Files:**
- Modify: `README.md`

- [ ] Document `docker build`, `docker run`, and `docker compose up --build`.
- [ ] Run the full pytest suite.
- [ ] If Docker is available, run `docker build` and a container smoke test. If Docker is unavailable, record that limitation.
