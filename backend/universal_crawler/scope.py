from enum import StrEnum
from pathlib import PurePosixPath
from urllib.parse import urlparse

from .config import CrawlConfig
from .url_tools import same_site


class ScopeAction(StrEnum):
    CRAWL = "crawl"
    DOWNLOAD = "download"
    SKIP = "skip"


HTML_TYPES = {"text/html", "application/xhtml+xml"}
ASSET_SUFFIXES = {
    ".css",
    ".js",
    ".mjs",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".mp4",
    ".webm",
    ".mp3",
    ".pdf",
    ".zip",
    ".json",
    ".xml",
}


class ScopePolicy:
    def __init__(self, config: CrawlConfig) -> None:
        self.config = config

    def decide(self, url: str, content_type: str | None, depth: int) -> ScopeAction:
        media_type = (content_type or "").split(";")[0].strip().lower()
        is_html = media_type in HTML_TYPES or (media_type == "" and not _looks_like_asset(url))
        if is_html and depth > self.config.max_depth:
            return ScopeAction.SKIP
        if same_site(self.config.start_url, url):
            return ScopeAction.CRAWL if is_html else ScopeAction.DOWNLOAD
        if self.config.include_third_party_assets and not is_html:
            return ScopeAction.DOWNLOAD
        return ScopeAction.SKIP


def _looks_like_asset(url: str) -> bool:
    suffix = PurePosixPath(urlparse(url).path).suffix.lower()
    return suffix in ASSET_SUFFIXES
