# Universal Crawler

English · [简体中文](README.zh-CN.md)

A local web-crawling utility with an asynchronous Python core, command-line interface and FastAPI web GUI. It captures authorized HTTP(S) pages and resources into a local archive with a manifest and SQLite job state.

> Use it only on sites you own, administer or have explicit permission to crawl. The current implementation does not automatically enforce robots.txt rules; check the site's policies yourself, respect access controls and rate limits, and scope the crawl accordingly. Avoid collecting private or copyrighted material without permission. Keep the local web GUI private; the included Docker Compose port mapping may expose it to other hosts unless restricted by local networking/firewall configuration.

## Complete local exercise: archive your own two-page test site

After completing the backend setup below, create a new fixture directory (choose another name if it already exists) and run Python's server on loopback only:

```sh
mkdir fixture-demo
printf '<a href="about.html">About</a>\n' > fixture-demo/index.html
printf '<h1>Demo about page</h1>\n' > fixture-demo/about.html
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory fixture-demo
```

In a second terminal return to backend and use a fresh output directory:

```sh
.venv/bin/universal-crawler crawl http://127.0.0.1:8000/ --output ./downloads/fixture-demo-01 --max-depth 1 --max-urls 5 --concurrency 1 --per-host 1 --no-third-party-assets
```

Expect a terminal summary of Crawl ... downloaded=... failed=... skipped=..., plus manifest.json, crawler.sqlite and saved local files. The manifest should describe the entry and about.html results; exact counts/status depend on execution. On Windows create the same fixture with PowerShell New-Item and Set-Content, and use .venv\\Scripts\\python.exe or .venv\\Scripts\\universal-crawler.exe. Stop the localhost server with Ctrl+C afterward.

If results are missing, check http://127.0.0.1:8000/ in a browser, both files, output permissions and manifest skip/errors. No external crawl or higher request rates are needed.

## Features

- Recursive same-site HTML crawling and resource downloads.
- URL extraction from HTML attributes and CSS `url(...)` / `@import`.
- Optional third-party static assets; unrelated third-party HTML is skipped by default.
- Local `manifest.json` reports status, content type, local path, size, skip reason and error; SQLite stores job/resource state.
- Local GUI and CLI; Docker packaging for reproducible setup.

## Setup

Requires Python 3.11 or newer or Docker. From the repository root:

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

## Local GUI

From `backend/`:

```bash
.venv/bin/python -m uvicorn universal_crawler.server:create_app --factory --host 127.0.0.1 --port 8787
```

Open http://127.0.0.1:8787/. For Docker, run `docker compose up --build` from the repository root with local-only networking. The included volume maps `./downloads` to `/app/downloads`; choose the container path in the GUI.

## CLI

Use local fixture pages (e.g. a static test server on port 8000) to verify behavior before any authorized external run:

```bash
.venv/bin/universal-crawler crawl http://127.0.0.1:8000/ --output ./downloads/fixture --max-depth 1 --max-urls 20 --concurrency 2 --per-host 1 --no-third-party-assets
```

The CLI also exposes timeout, retry, crawl-depth and URL limit controls. Use low limits and stop on any unexpected access denial or overload. Third-party asset downloads can be explicitly disabled.

## Archive layout

```text
downloads/fixture/
  manifest.json
  crawler.sqlite
  files/
    http/
      .../
```

- Same-site HTML recursion stops at depth/URL limits.
- The default scope includes same-site resources and referenced third-party static assets; unrelated third-party HTML and unsupported schemes such as mailto, tel, javascript or data are skipped.
- An archive is not guaranteed to reproduce server-side behavior, authentication or dynamic applications offline.

## Source layout

- `backend/universal_crawler/` — CLI, server, engine, fetcher, extractors, scope, storage and static GUI.
- `backend/tests/` — CLI, engine, extractor/storage, URL scope, GUI-server and packaging tests.
- `Dockerfile`, `docker-compose.yml` — container packaging.

## License

No standalone LICENSE was found; confirm permission before reuse or redistribution. Third-party resources retain their respective licenses.
