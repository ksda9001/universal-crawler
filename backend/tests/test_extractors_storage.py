import json

from universal_crawler.extractors import extract_css_urls, extract_html_urls
from universal_crawler.storage import ManifestRecord, StorageWriter


def test_extract_html_urls_reads_common_attributes():
    html = """
    <a href="/page"></a>
    <img src="/img.png" srcset="/small.png 1x, /large.png 2x">
    <script src="/app.js"></script>
    <link href="/style.css" rel="stylesheet">
    <video poster="/poster.jpg"><source src="/movie.mp4"></video>
    <object data="/file.pdf"></object>
    <form action="/submit"></form>
    """

    assert extract_html_urls("https://example.com/docs/", html) == {
        "https://example.com/page",
        "https://example.com/img.png",
        "https://example.com/small.png",
        "https://example.com/large.png",
        "https://example.com/app.js",
        "https://example.com/style.css",
        "https://example.com/poster.jpg",
        "https://example.com/movie.mp4",
        "https://example.com/file.pdf",
        "https://example.com/submit",
    }


def test_extract_css_urls_reads_url_and_import():
    css = "@import '/base.css'; body { background: url('../img/bg.png#x'); }"

    assert extract_css_urls("https://example.com/css/site.css", css) == {
        "https://example.com/base.css",
        "https://example.com/img/bg.png",
    }


def test_storage_writer_creates_safe_paths_and_manifest(tmp_path):
    writer = StorageWriter(tmp_path)
    path = writer.path_for("https://example.com/docs/?id=1", "text/html")

    writer.write_bytes(path, b"<html></html>")
    writer.append_manifest(
        ManifestRecord(
            url="https://example.com/docs/?id=1",
            status=200,
            content_type="text/html",
            local_path=str(path.relative_to(tmp_path)),
            size=13,
            elapsed_ms=5,
            skipped_reason=None,
            error=None,
        )
    )

    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert path.exists()
    assert path.name.startswith("index.")
    assert path.suffix == ".html"
    assert manifest[0]["url"] == "https://example.com/docs/?id=1"


def test_storage_writer_avoids_path_collisions(tmp_path):
    writer = StorageWriter(tmp_path)

    first = writer.path_for("https://example.com/app.js?v=1", "application/javascript")
    second = writer.path_for("https://example.com/app.js?v=2", "application/javascript")

    assert first != second
    assert first.suffix == ".js"
    assert second.suffix == ".js"
