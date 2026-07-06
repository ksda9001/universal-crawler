# Universal Crawler

High-performance local Web GUI crawler with a reusable async Python crawler core and CLI.

## What It Does

- Crawls HTTP and HTTPS websites from a starting URL.
- Recursively crawls same-site HTML pages.
- Downloads same-site resources and referenced third-party static assets.
- Extracts URLs from HTML attributes and CSS `url(...)` / `@import`.
- Writes downloaded files under a local `files/` tree.
- Writes `manifest.json` with status, content type, local path, size, skip reason, and error details.
- Stores job/resource state in `crawler.sqlite`.
- Provides both a CLI and a local Web GUI.

`robots.txt` disallow rules are ignored by default. Keep concurrency, depth, and max URL limits conservative for sites you do not control.

## Docker Quick Start

Start the Web GUI with Docker Compose:

```bash
cd /workspace/projects/universal-crawler
docker compose up --build
```

Open:

```text
http://127.0.0.1:8787/
```

Use `/app/downloads` as the output directory in the GUI. Docker Compose maps it to `./downloads` on the host.

Build and run without Compose:

```bash
cd /workspace/projects/universal-crawler
docker build -t universal-crawler:latest .
docker run --rm \
  -p 8787:8787 \
  -v "$(pwd)/downloads:/app/downloads" \
  universal-crawler:latest
```

Run the CLI through Docker:

```bash
docker run --rm \
  -v "$(pwd)/downloads:/app/downloads" \
  universal-crawler:latest \
  universal-crawler crawl https://example.com \
    --output /app/downloads/example \
    --max-depth 3 \
    --max-urls 5000 \
    --concurrency 32 \
    --per-host 8
```

## Setup

```bash
cd /workspace/projects/universal-crawler/backend
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
```

## Run Tests

```bash
cd /workspace/projects/universal-crawler/backend
.venv/bin/python -m pytest -q
```

## CLI

```bash
cd /workspace/projects/universal-crawler/backend
.venv/bin/universal-crawler crawl https://example.com \
  --output ./downloads/example \
  --max-depth 3 \
  --max-urls 5000 \
  --concurrency 32 \
  --per-host 8 \
  --timeout 20 \
  --retries 2
```

## Web GUI

```bash
cd /workspace/projects/universal-crawler/backend
.venv/bin/python -m uvicorn universal_crawler.server:create_app \
  --factory \
  --host 127.0.0.1 \
  --port 8787
```

Open:

```text
http://127.0.0.1:8787/
```

## Output Layout

```text
downloads/example/
  manifest.json
  crawler.sqlite
  files/
    https/
      example.com/
        index.html
        assets/
          app.js
```

## Scope Rules

- Same-site HTML pages are recursively crawled until `--max-depth` or `--max-urls` is reached.
- Same-site resources are downloaded.
- Third-party static assets are downloaded by default.
- Third-party HTML pages are skipped by default.
- Unsupported schemes such as `mailto:`, `tel:`, `javascript:`, and `data:` are skipped.

## Notes

Use this crawler only for sites you own, administer, or have permission to crawl.
