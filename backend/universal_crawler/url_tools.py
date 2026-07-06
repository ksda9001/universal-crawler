from urllib.parse import urldefrag, urljoin, urlparse, urlunparse


UNSUPPORTED_SCHEMES = {"mailto", "tel", "javascript", "data", "ftp"}


def normalize_url(base_url: str, raw_url: str) -> str | None:
    if not raw_url:
        return None
    joined = urljoin(base_url, raw_url.strip())
    without_fragment, _ = urldefrag(joined)
    parsed = urlparse(without_fragment)
    scheme = parsed.scheme.lower()
    if scheme in UNSUPPORTED_SCHEMES or scheme not in {"http", "https"}:
        return None
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        return None
    netloc = hostname
    if parsed.port:
        netloc = f"{hostname}:{parsed.port}"
    path = parsed.path or "/"
    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def same_site(left_url: str, right_url: str) -> bool:
    left = urlparse(left_url).hostname
    right = urlparse(right_url).hostname
    return (left or "").lower() == (right or "").lower()
