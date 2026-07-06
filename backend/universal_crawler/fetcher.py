from __future__ import annotations

from dataclasses import dataclass
import time

import aiohttp

from .config import CrawlConfig


@dataclass(slots=True)
class FetchResult:
    url: str
    status: int | None
    content_type: str | None
    body: bytes
    elapsed_ms: int
    error: str | None = None


class Fetcher:
    def __init__(self, config: CrawlConfig) -> None:
        self.config = config
        self.session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> Fetcher:
        timeout = aiohttp.ClientTimeout(total=self.config.timeout)
        connector = aiohttp.TCPConnector(
            limit=self.config.concurrency,
            limit_per_host=self.config.per_host,
            ttl_dns_cache=300,
        )
        self.session = aiohttp.ClientSession(timeout=timeout, connector=connector)
        return self

    async def __aexit__(self, *_exc_info) -> None:
        if self.session:
            await self.session.close()

    async def fetch(self, url: str) -> FetchResult:
        if self.session is None:
            raise RuntimeError("Fetcher must be used as an async context manager")
        last_error: str | None = None
        for attempt in range(self.config.retries + 1):
            started = time.perf_counter()
            try:
                async with self.session.get(url, allow_redirects=True) as response:
                    chunks: list[bytes] = []
                    async for chunk in response.content.iter_chunked(64 * 1024):
                        chunks.append(chunk)
                    elapsed_ms = int((time.perf_counter() - started) * 1000)
                    result = FetchResult(
                        url=str(response.url),
                        status=response.status,
                        content_type=response.headers.get("content-type"),
                        body=b"".join(chunks),
                        elapsed_ms=elapsed_ms,
                    )
                    if response.status >= 500 and attempt < self.config.retries:
                        last_error = f"HTTP {response.status}"
                        continue
                    return result
            except (aiohttp.ClientError, TimeoutError) as exc:
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                last_error = str(exc) or exc.__class__.__name__
                if attempt >= self.config.retries:
                    return FetchResult(
                        url=url,
                        status=None,
                        content_type=None,
                        body=b"",
                        elapsed_ms=elapsed_ms,
                        error=last_error,
                    )
        return FetchResult(
            url=url,
            status=None,
            content_type=None,
            body=b"",
            elapsed_ms=0,
            error=last_error or "fetch failed",
        )
