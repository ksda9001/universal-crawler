from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

from .config import CrawlConfig
from .extractors import extract_css_urls, extract_html_urls
from .fetcher import Fetcher, FetchResult
from .scope import ScopeAction, ScopePolicy
from .state import CrawlDatabase
from .storage import ManifestRecord, StorageWriter
from .url_tools import normalize_url, same_site


@dataclass(slots=True)
class QueueItem:
    url: str
    depth: int


class CrawlerEngine:
    def __init__(self, config: CrawlConfig) -> None:
        self.config = config
        self.storage = StorageWriter(config.output_dir)
        self.database = CrawlDatabase(config.output_dir / "crawler.sqlite")
        self.policy = ScopePolicy(config)
        self.events: asyncio.Queue[dict] = asyncio.Queue()
        self.job_id: str | None = None
        self._pause_event = asyncio.Event()
        self._pause_event.set()
        self._stop_requested = False
        self._seen: set[str] = set()
        self._scheduled = 0

    def pause(self) -> None:
        self._pause_event.clear()
        if self.job_id:
            self.database.update_job_state(self.job_id, "paused")

    def resume(self) -> None:
        self._pause_event.set()
        if self.job_id:
            self.database.update_job_state(self.job_id, "running")

    def stop(self) -> None:
        self._stop_requested = True
        self._pause_event.set()
        if self.job_id:
            self.database.update_job_state(self.job_id, "stopped")

    async def run(self) -> dict:
        self.job_id = self.database.create_job(self.config)
        if self._stop_requested:
            self.database.update_job_state(self.job_id, "stopped")
            return self._summary("stopped")

        queue: asyncio.Queue[QueueItem | None] = asyncio.Queue()
        self._schedule(queue, self.config.start_url, 0)

        async with Fetcher(self.config) as fetcher:
            workers = [
                asyncio.create_task(self._worker(queue, fetcher))
                for _ in range(min(self.config.concurrency, self.config.max_urls))
            ]
            await queue.join()
            for _ in workers:
                await queue.put(None)
            await asyncio.gather(*workers)

        final_state = "stopped" if self._stop_requested else "completed"
        self.database.update_job_state(self.job_id, final_state)
        await self._emit({"type": "complete", "state": final_state})
        return self._summary(final_state)

    async def _worker(self, queue: asyncio.Queue[QueueItem | None], fetcher: Fetcher) -> None:
        while True:
            item = await queue.get()
            try:
                if item is None:
                    return
                if self._stop_requested:
                    continue
                await self._pause_event.wait()
                if self._stop_requested:
                    continue
                result = await fetcher.fetch(item.url)
                await self._handle_result(queue, item, result)
            finally:
                queue.task_done()

    async def _handle_result(
        self,
        queue: asyncio.Queue[QueueItem | None],
        item: QueueItem,
        result: FetchResult,
    ) -> None:
        content_type = result.content_type
        local_path: Path | None = None
        if result.error is None:
            local_path = self.storage.path_for(result.url, content_type)
            self.storage.write_bytes(local_path, result.body)

        record = ManifestRecord(
            url=result.url,
            status=result.status,
            content_type=content_type,
            local_path=str(local_path.relative_to(self.config.output_dir)) if local_path else None,
            size=len(result.body),
            elapsed_ms=result.elapsed_ms,
            skipped_reason=None,
            error=result.error,
        )
        self.storage.append_manifest(record)
        self.database.record_resource(self.job_id_or_raise, record)
        await self._emit({"type": "resource", "url": result.url, "status": result.status})

        if result.error or result.status is None or result.status >= 400:
            return
        media_type = (content_type or "").split(";")[0].strip().lower()
        if media_type in {"text/html", "application/xhtml+xml"} and same_site(
            self.config.start_url, result.url
        ):
            for discovered in extract_html_urls(result.url, result.body.decode("utf-8", "ignore")):
                self._schedule(queue, discovered, item.depth + 1)
        elif media_type == "text/css":
            for discovered in extract_css_urls(result.url, result.body.decode("utf-8", "ignore")):
                self._schedule(queue, discovered, item.depth + 1)

    def _schedule(self, queue: asyncio.Queue[QueueItem | None], url: str, depth: int) -> None:
        normalized = normalize_url(self.config.start_url, url)
        if not normalized or normalized in self._seen or self._scheduled >= self.config.max_urls:
            return
        action = self.policy.decide(normalized, None, depth)
        if action == ScopeAction.SKIP:
            self._record_skip(normalized, "outside scope or depth")
            return
        self._seen.add(normalized)
        self._scheduled += 1
        if self.job_id:
            self.database.set_discovered(self.job_id, self._scheduled)
        queue.put_nowait(QueueItem(normalized, depth))

    def _record_skip(self, url: str, reason: str) -> None:
        if not self.job_id:
            return
        record = ManifestRecord(
            url=url,
            status=None,
            content_type=None,
            local_path=None,
            size=0,
            elapsed_ms=0,
            skipped_reason=reason,
            error=None,
        )
        self.storage.append_manifest(record)
        self.database.record_resource(self.job_id, record)

    async def _emit(self, event: dict) -> None:
        await self.events.put(event)

    @property
    def job_id_or_raise(self) -> str:
        if not self.job_id:
            raise RuntimeError("job not created")
        return self.job_id

    def _summary(self, state: str) -> dict:
        summary = self.database.summary(self.job_id_or_raise)
        summary["state"] = state
        return summary
