from __future__ import annotations

from collections.abc import Iterable

from bs4 import BeautifulSoup
import tinycss2

from .url_tools import normalize_url


HTML_URL_ATTRIBUTES = ("href", "src", "poster", "data", "action")


def extract_html_urls(base_url: str, html: str) -> set[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls: set[str] = set()
    for tag in soup.find_all(True):
        for attribute in HTML_URL_ATTRIBUTES:
            value = tag.get(attribute)
            if isinstance(value, str):
                _add_normalized(urls, base_url, value)
        srcset = tag.get("srcset")
        if isinstance(srcset, str):
            for candidate in _srcset_urls(srcset):
                _add_normalized(urls, base_url, candidate)
    return urls


def extract_css_urls(base_url: str, css: str) -> set[str]:
    urls: set[str] = set()
    rules = tinycss2.parse_stylesheet(css, skip_comments=True, skip_whitespace=True)
    for rule in rules:
        if rule.type == "at-rule" and rule.lower_at_keyword == "import":
            for value in _urls_from_tokens(rule.prelude):
                _add_normalized(urls, base_url, value)
        content = getattr(rule, "content", None)
        if content:
            for value in _urls_from_tokens(content):
                _add_normalized(urls, base_url, value)
    return urls


def _srcset_urls(srcset: str) -> Iterable[str]:
    for item in srcset.split(","):
        candidate = item.strip().split()
        if candidate:
            yield candidate[0]


def _urls_from_tokens(tokens: list) -> Iterable[str]:
    for token in tokens:
        if token.type == "url":
            yield token.value
        elif token.type == "string":
            yield token.value
        elif token.type == "function" and token.lower_name == "url":
            for argument in token.arguments:
                if argument.type in {"string", "ident"}:
                    yield argument.value
        elif hasattr(token, "content") and token.content:
            yield from _urls_from_tokens(token.content)


def _add_normalized(urls: set[str], base_url: str, raw_url: str) -> None:
    normalized = normalize_url(base_url, raw_url)
    if normalized:
        urls.add(normalized)
