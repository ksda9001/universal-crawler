import asyncio

from fastapi.testclient import TestClient

from universal_crawler import server


def test_root_returns_gui():
    client = TestClient(server.create_app())

    response = client.get("/")

    assert response.status_code == 200
    assert "Universal Crawler" in response.text


def test_job_lifecycle_endpoints(monkeypatch, tmp_path):
    class FakeEngine:
        def __init__(self, config):
            self.config = config
            self.events = asyncio.Queue()
            self.paused = False
            self.stopped = False

        def pause(self):
            self.paused = True

        def resume(self):
            self.paused = False

        def stop(self):
            self.stopped = True

        async def run(self):
            await self.events.put({"type": "resource", "url": self.config.start_url, "status": 200})
            await self.events.put({"type": "complete", "state": "completed"})
            return {"state": "completed", "downloaded": 1, "failed": 0, "skipped": 0}

    monkeypatch.setattr(server, "CrawlerEngine", FakeEngine)
    client = TestClient(server.create_app())

    response = client.post(
        "/api/jobs",
        json={
            "start_url": "https://example.com",
            "output_dir": str(tmp_path),
            "max_depth": 1,
            "max_urls": 10,
            "concurrency": 2,
            "per_host": 1,
            "timeout": 5,
            "retries": 0,
        },
    )
    assert response.status_code == 200
    job_id = response.json()["job_id"]

    detail = client.get(f"/api/jobs/{job_id}")
    assert detail.status_code == 200
    assert detail.json()["job_id"] == job_id

    assert client.post(f"/api/jobs/{job_id}/pause").json()["state"] == "paused"
    assert client.post(f"/api/jobs/{job_id}/resume").json()["state"] == "running"
    assert client.post(f"/api/jobs/{job_id}/stop").json()["state"] == "stopped"


def test_invalid_job_payload_returns_400(tmp_path):
    client = TestClient(server.create_app())

    response = client.post(
        "/api/jobs",
        json={"start_url": "ftp://example.com", "output_dir": str(tmp_path)},
    )

    assert response.status_code == 400
    assert "start_url must be http or https" in response.text
