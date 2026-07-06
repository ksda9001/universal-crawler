from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_dockerfile_runs_web_gui_on_container_port_8787():
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "FROM python:3.11-slim" in dockerfile
    assert "EXPOSE 8787" in dockerfile
    assert "uvicorn" in dockerfile
    assert "universal_crawler.server:create_app" in dockerfile
    assert "--host" in dockerfile
    assert "0.0.0.0" in dockerfile
    assert "--port" in dockerfile
    assert "8787" in dockerfile


def test_docker_compose_maps_port_and_download_volume():
    compose = (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")

    assert "universal-crawler:" in compose
    assert '"8787:8787"' in compose
    assert "./downloads:/app/downloads" in compose


def test_dockerignore_excludes_generated_and_runtime_files():
    dockerignore = (PROJECT_ROOT / ".dockerignore").read_text(encoding="utf-8")

    for pattern in [".git", ".venv", ".pytest_cache", "*.egg-info", "downloads"]:
        assert pattern in dockerignore
