# Docker Packaging Design

## Purpose

Package Universal Crawler so it can be started with Docker or Docker Compose without creating a local Python virtual environment.

## Scope

- Add one production-oriented `Dockerfile`.
- Add `.dockerignore` to keep virtual environments, caches, generated package metadata, and crawl output out of the image build context.
- Add `docker-compose.yml` for one-command local Web GUI startup.
- Run the Web GUI by default on `0.0.0.0:8787` inside the container.
- Mount `./downloads` from the host to `/app/downloads` inside the container.
- Keep the existing CLI available in the image through the installed Python package.

## Runtime Shape

The image installs the backend package into a slim Python runtime and starts:

```bash
uvicorn universal_crawler.server:create_app --factory --host 0.0.0.0 --port 8787
```

The GUI is then available on the host at:

```text
http://127.0.0.1:8787/
```

## Verification

The environment used to build this project does not currently provide the `docker` command, so verification will include:

- Existing Python test suite.
- Static pytest checks for Dockerfile, Compose, and ignore-file content.

