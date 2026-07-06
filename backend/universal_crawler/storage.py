from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import mimetypes
from pathlib import Path
import re
from urllib.parse import unquote, urlparse


@dataclass(slots=True)
class ManifestRecord:
    url: str
    status: int | None
    content_type: str | None
    local_path: str | None
    size: int
    elapsed_ms: int
    skipped_reason: str | None
    error: str | None


class StorageWriter:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.files_root = self.root / "files"
        self.manifest_path = self.root / "manifest.json"
        self.root.mkdir(parents=True, exist_ok=True)
        self.files_root.mkdir(parents=True, exist_ok=True)

    def path_for(self, url: str, content_type: str | None) -> Path:
        parsed = urlparse(url)
        host = _safe_segment(parsed.netloc.lower())
        raw_parts = [part for part in unquote(parsed.path).split("/") if part]
        safe_parts = [_safe_segment(part) for part in raw_parts]
        extension = _extension_for(url, content_type)

        if not safe_parts:
            safe_parts = [f"index{extension}"]
        elif "." not in safe_parts[-1]:
            safe_parts.append(f"index{extension}")
        elif extension and not Path(safe_parts[-1]).suffix:
            safe_parts[-1] = f"{safe_parts[-1]}{extension}"

        if parsed.query:
            safe_parts[-1] = _add_hash_suffix(safe_parts[-1], url)

        return self.files_root / parsed.scheme.lower() / host / Path(*safe_parts)

    def write_bytes(self, path: Path, body: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def append_manifest(self, record: ManifestRecord) -> None:
        existing: list[dict] = []
        if self.manifest_path.exists():
            existing = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        existing.append(asdict(record))
        tmp = self.manifest_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(existing, indent=2, sort_keys=True), encoding="utf-8")
        tmp.replace(self.manifest_path)


def _safe_segment(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return cleaned or "_"


def _add_hash_suffix(filename: str, url: str) -> str:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]
    path = Path(filename)
    if path.suffix:
        return f"{path.stem}.{digest}{path.suffix}"
    return f"{filename}.{digest}"


def _extension_for(url: str, content_type: str | None) -> str:
    media_type = (content_type or "").split(";")[0].strip().lower()
    if media_type == "text/html":
        return ".html"
    if media_type in {"application/javascript", "text/javascript"}:
        return ".js"
    if media_type == "text/css":
        return ".css"
    guessed = mimetypes.guess_extension(media_type) if media_type else None
    if guessed:
        return guessed
    suffix = Path(urlparse(url).path).suffix
    return suffix or ".bin"
