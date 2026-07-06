from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class CrawlConfig:
    start_url: str
    output_dir: Path
    max_depth: int = 3
    max_urls: int = 5000
    concurrency: int = 32
    per_host: int = 8
    timeout: float = 20.0
    retries: int = 2
    include_third_party_assets: bool = True

    def __post_init__(self) -> None:
        if not self.start_url.startswith(("http://", "https://")):
            raise ValueError("start_url must be http or https")
        if self.max_depth < 0:
            raise ValueError("max_depth must be >= 0")
        if self.max_urls < 1:
            raise ValueError("max_urls must be >= 1")
        if self.concurrency < 1:
            raise ValueError("concurrency must be >= 1")
        if self.per_host < 1:
            raise ValueError("per_host must be >= 1")
        if self.timeout <= 0:
            raise ValueError("timeout must be > 0")
        if self.retries < 0:
            raise ValueError("retries must be >= 0")
        self.output_dir = Path(self.output_dir)
