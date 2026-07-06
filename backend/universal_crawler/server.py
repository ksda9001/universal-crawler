from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import uuid

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import CrawlConfig
from .engine import CrawlerEngine


class JobRequest(BaseModel):
    start_url: str
    output_dir: str
    max_depth: int = 3
    max_urls: int = 5000
    concurrency: int = 32
    per_host: int = 8
    timeout: float = 20.0
    retries: int = 2
    include_third_party_assets: bool = True


@dataclass(slots=True)
class JobRecord:
    job_id: str
    config: CrawlConfig
    engine: CrawlerEngine
    state: str = "running"
    summary: dict[str, Any] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    task: asyncio.Task | None = None


def create_app() -> FastAPI:
    app = FastAPI(title="Universal Crawler")
    static_dir = Path(__file__).with_name("static")
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
    jobs: dict[str, JobRecord] = {}

    @app.get("/")
    async def index():
        return FileResponse(static_dir / "index.html")

    @app.post("/api/jobs")
    async def create_job(payload: JobRequest):
        try:
            config = CrawlConfig(
                start_url=payload.start_url,
                output_dir=Path(payload.output_dir),
                max_depth=payload.max_depth,
                max_urls=payload.max_urls,
                concurrency=payload.concurrency,
                per_host=payload.per_host,
                timeout=payload.timeout,
                retries=payload.retries,
                include_third_party_assets=payload.include_third_party_assets,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        job_id = uuid.uuid4().hex
        engine = CrawlerEngine(config)
        record = JobRecord(job_id=job_id, config=config, engine=engine)
        jobs[job_id] = record
        record.task = asyncio.create_task(_run_job(record))
        return {"job_id": job_id, "state": record.state}

    @app.get("/api/jobs")
    async def list_jobs():
        return {"jobs": [_job_payload(record) for record in jobs.values()]}

    @app.get("/api/jobs/{job_id}")
    async def get_job(job_id: str):
        return _job_payload(_get_job(jobs, job_id))

    @app.post("/api/jobs/{job_id}/pause")
    async def pause_job(job_id: str):
        record = _get_job(jobs, job_id)
        record.engine.pause()
        record.state = "paused"
        return _job_payload(record)

    @app.post("/api/jobs/{job_id}/resume")
    async def resume_job(job_id: str):
        record = _get_job(jobs, job_id)
        record.engine.resume()
        record.state = "running"
        return _job_payload(record)

    @app.post("/api/jobs/{job_id}/stop")
    async def stop_job(job_id: str):
        record = _get_job(jobs, job_id)
        record.engine.stop()
        record.state = "stopped"
        return _job_payload(record)

    @app.get("/api/jobs/{job_id}/manifest")
    async def get_manifest(job_id: str):
        record = _get_job(jobs, job_id)
        manifest_path = record.config.output_dir / "manifest.json"
        return {
            "job_id": job_id,
            "manifest_path": str(manifest_path),
            "exists": manifest_path.exists(),
        }

    @app.websocket("/api/jobs/{job_id}/events")
    async def job_events(websocket: WebSocket, job_id: str):
        record = _get_job(jobs, job_id)
        await websocket.accept()
        try:
            for event in record.events:
                await websocket.send_json(event)
            while True:
                if record.state in {"completed", "failed", "stopped"} and record.engine.events.empty():
                    await websocket.send_json({"type": "state", "state": record.state})
                    return
                try:
                    event = await asyncio.wait_for(record.engine.events.get(), timeout=1)
                except TimeoutError:
                    await websocket.send_json({"type": "heartbeat", "state": record.state})
                    continue
                record.events.append(event)
                await websocket.send_json(event)
        except WebSocketDisconnect:
            return

    async def _run_job(record: JobRecord) -> None:
        try:
            record.summary = await record.engine.run()
            record.state = record.summary.get("state", "completed")
        except Exception as exc:  # pragma: no cover - defensive server boundary
            record.state = "failed"
            record.summary = {"state": "failed", "error": str(exc)}
            await record.engine.events.put({"type": "error", "error": str(exc)})

    return app


def _get_job(jobs: dict[str, JobRecord], job_id: str) -> JobRecord:
    record = jobs.get(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="job not found")
    return record


def _job_payload(record: JobRecord) -> dict[str, Any]:
    return {
        "job_id": record.job_id,
        "state": record.state,
        "start_url": record.config.start_url,
        "output_dir": str(record.config.output_dir),
        "summary": record.summary,
    }
