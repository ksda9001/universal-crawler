from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import sqlite3
import time
import uuid

from .config import CrawlConfig
from .storage import ManifestRecord


class CrawlDatabase:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self.connection.close()

    def create_job(self, config: CrawlConfig) -> str:
        job_id = uuid.uuid4().hex
        now = time.time()
        self.connection.execute(
            """
            INSERT INTO jobs (
              id, start_url, output_dir, state, created_at, updated_at,
              discovered, downloaded, failed, skipped, bytes_downloaded
            )
            VALUES (?, ?, ?, 'running', ?, ?, 0, 0, 0, 0, 0)
            """,
            (job_id, config.start_url, str(config.output_dir), now, now),
        )
        self.connection.commit()
        return job_id

    def update_job_state(self, job_id: str, state: str) -> None:
        self.connection.execute(
            "UPDATE jobs SET state = ?, updated_at = ? WHERE id = ?",
            (state, time.time(), job_id),
        )
        self.connection.commit()

    def set_discovered(self, job_id: str, discovered: int) -> None:
        self.connection.execute(
            "UPDATE jobs SET discovered = ?, updated_at = ? WHERE id = ?",
            (discovered, time.time(), job_id),
        )
        self.connection.commit()

    def record_resource(self, job_id: str, record: ManifestRecord) -> None:
        payload = asdict(record)
        self.connection.execute(
            """
            INSERT INTO resources (
              job_id, url, status, content_type, local_path, size,
              elapsed_ms, skipped_reason, error, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                payload["url"],
                payload["status"],
                payload["content_type"],
                payload["local_path"],
                payload["size"],
                payload["elapsed_ms"],
                payload["skipped_reason"],
                payload["error"],
                time.time(),
            ),
        )
        failed_delta = 1 if record.error or (record.status is not None and record.status >= 400) else 0
        skipped_delta = 1 if record.skipped_reason else 0
        downloaded_delta = 1 if record.local_path else 0
        self.connection.execute(
            """
            UPDATE jobs
            SET downloaded = downloaded + ?,
                failed = failed + ?,
                skipped = skipped + ?,
                bytes_downloaded = bytes_downloaded + ?,
                updated_at = ?
            WHERE id = ?
            """,
            (downloaded_delta, failed_delta, skipped_delta, record.size, time.time(), job_id),
        )
        self.connection.commit()

    def summary(self, job_id: str) -> dict:
        row = self.connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        return dict(row)

    def _init_schema(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
              id TEXT PRIMARY KEY,
              start_url TEXT NOT NULL,
              output_dir TEXT NOT NULL,
              state TEXT NOT NULL,
              created_at REAL NOT NULL,
              updated_at REAL NOT NULL,
              discovered INTEGER NOT NULL,
              downloaded INTEGER NOT NULL,
              failed INTEGER NOT NULL,
              skipped INTEGER NOT NULL,
              bytes_downloaded INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resources (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              job_id TEXT NOT NULL,
              url TEXT NOT NULL,
              status INTEGER,
              content_type TEXT,
              local_path TEXT,
              size INTEGER NOT NULL,
              elapsed_ms INTEGER NOT NULL,
              skipped_reason TEXT,
              error TEXT,
              created_at REAL NOT NULL,
              FOREIGN KEY(job_id) REFERENCES jobs(id)
            );
            """
        )
        self.connection.commit()
