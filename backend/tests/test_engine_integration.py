import json

from aiohttp import web
import pytest

from universal_crawler.config import CrawlConfig
from universal_crawler.engine import CrawlerEngine


@pytest.fixture
async def test_site():
    async def index(_request):
        return web.Response(
            text="""
            <html>
              <head><link rel="stylesheet" href="/style.css"></head>
              <body>
                <a href="/about">About</a>
                <script src="/app.js"></script>
                <img src="/missing.png">
              </body>
            </html>
            """,
            content_type="text/html",
        )

    async def about(_request):
        return web.Response(text="<html><body>About</body></html>", content_type="text/html")

    async def style(_request):
        return web.Response(
            text="body { background-image: url('/bg.png'); }",
            content_type="text/css",
        )

    async def script(_request):
        return web.Response(text="console.log('ok')", content_type="application/javascript")

    async def image(_request):
        return web.Response(body=b"PNG", content_type="image/png")

    async def missing(_request):
        return web.Response(status=404, text="missing")

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/about", about)
    app.router.add_get("/style.css", style)
    app.router.add_get("/app.js", script)
    app.router.add_get("/bg.png", image)
    app.router.add_get("/missing.png", missing)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    socket = site._server.sockets[0]
    host, port = socket.getsockname()[:2]
    try:
        yield f"http://{host}:{port}"
    finally:
        await runner.cleanup()


async def test_engine_crawls_local_site_and_writes_manifest(tmp_path, test_site):
    config = CrawlConfig(
        start_url=f"{test_site}/",
        output_dir=tmp_path,
        max_depth=2,
        max_urls=20,
        concurrency=4,
        per_host=2,
        retries=0,
    )

    summary = await CrawlerEngine(config).run()

    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    by_path = {record["url"].replace(test_site, ""): record for record in manifest}
    assert summary["downloaded"] >= 5
    assert by_path["/"]["status"] == 200
    assert by_path["/about"]["status"] == 200
    assert by_path["/style.css"]["status"] == 200
    assert by_path["/app.js"]["status"] == 200
    assert by_path["/bg.png"]["status"] == 200
    assert by_path["/missing.png"]["status"] == 404
    assert (tmp_path / "crawler.sqlite").exists()


async def test_engine_stop_prevents_new_work(tmp_path, test_site):
    config = CrawlConfig(
        start_url=f"{test_site}/",
        output_dir=tmp_path,
        max_depth=2,
        max_urls=20,
        concurrency=1,
        per_host=1,
        retries=0,
    )
    engine = CrawlerEngine(config)

    engine.stop()
    summary = await engine.run()

    assert summary["state"] == "stopped"
    assert summary["downloaded"] == 0
