from pathlib import Path

from universal_crawler import cli


def test_parse_args_builds_crawl_config():
    args = cli.parse_args(
        [
            "crawl",
            "https://example.com",
            "--output",
            "downloads",
            "--max-depth",
            "4",
            "--max-urls",
            "100",
            "--concurrency",
            "12",
            "--per-host",
            "3",
            "--timeout",
            "9",
            "--retries",
            "1",
        ]
    )

    config = cli.config_from_args(args)

    assert config.start_url == "https://example.com"
    assert config.output_dir == Path("downloads")
    assert config.max_depth == 4
    assert config.max_urls == 100
    assert config.concurrency == 12
    assert config.per_host == 3
    assert config.timeout == 9
    assert config.retries == 1


def test_main_returns_error_for_invalid_config(capsys):
    result = cli.main(["crawl", "ftp://example.com", "--output", "downloads"])

    captured = capsys.readouterr()
    assert result == 2
    assert "start_url must be http or https" in captured.err


def test_main_runs_crawler(monkeypatch, capsys):
    class FakeEngine:
        def __init__(self, config):
            self.config = config

        async def run(self):
            return {"state": "completed", "downloaded": 3, "failed": 1, "skipped": 0}

    monkeypatch.setattr(cli, "CrawlerEngine", FakeEngine)

    result = cli.main(["crawl", "https://example.com", "--output", "downloads"])

    captured = capsys.readouterr()
    assert result == 0
    assert "completed" in captured.out
    assert "downloaded=3" in captured.out
