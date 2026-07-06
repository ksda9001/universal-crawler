from pathlib import Path

import pytest

from universal_crawler.config import CrawlConfig
from universal_crawler.scope import ScopeAction, ScopePolicy
from universal_crawler.url_tools import normalize_url


def test_normalize_url_resolves_relative_and_removes_fragment():
    assert (
        normalize_url("https://Example.com/docs/index.html", "../app.css#top")
        == "https://example.com/app.css"
    )


def test_normalize_url_rejects_unsupported_schemes():
    assert normalize_url("https://example.com", "mailto:test@example.com") is None
    assert normalize_url("https://example.com", "javascript:void(0)") is None
    assert normalize_url("https://example.com", "data:image/png;base64,abc") is None


def test_scope_policy_recurses_same_site_html_and_downloads_third_party_assets():
    config = CrawlConfig(start_url="https://example.com", output_dir=Path("out"))
    policy = ScopePolicy(config)

    assert policy.decide("https://example.com/about", "text/html", 1) == ScopeAction.CRAWL
    assert (
        policy.decide("https://cdn.example.net/app.js", "application/javascript", 1)
        == ScopeAction.DOWNLOAD
    )
    assert policy.decide("https://other.example/page", "text/html", 1) == ScopeAction.SKIP


def test_scope_policy_enforces_depth_limit():
    config = CrawlConfig(start_url="https://example.com", output_dir=Path("out"), max_depth=1)
    policy = ScopePolicy(config)

    assert policy.decide("https://example.com/deep", "text/html", 2) == ScopeAction.SKIP


def test_config_rejects_invalid_concurrency():
    with pytest.raises(ValueError):
        CrawlConfig(start_url="https://example.com", output_dir=Path("out"), concurrency=0)
