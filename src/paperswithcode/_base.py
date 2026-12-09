"""Transport-independent pieces shared by the sync and async clients."""

from __future__ import annotations

import contextlib
import datetime as dt
import random
import time
from collections import OrderedDict
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import httpx

from . import __version__

DEFAULT_BASE_URL = "https://paperswithcode.co/api/v1"
DEFAULT_USER_AGENT = f"PyPapersWithCode/{__version__}"
DEFAULT_TIMEOUT = 30.0

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def encode_params(params: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Turn Python values into query parameters.

    * ``None`` values are dropped;
    * booleans become ``true`` / ``false``;
    * dates become ``YYYY-MM-DD``;
    * ``fields`` given as a sequence is comma-joined;
    * other sequences are repeated (``author=a&author=b``).
    """
    out: list[tuple[str, str]] = []
    for key, value in params.items():
        if value is None:
            continue
        if key == "fields" and not isinstance(value, str):
            out.append((key, ",".join(value)))
        elif isinstance(value, bool):
            out.append((key, "true" if value else "false"))
        elif isinstance(value, (dt.date, dt.datetime)):
            out.append((key, value.isoformat()[:10]))
        elif isinstance(value, (list, tuple, set)):
            out.extend((key, str(v)) for v in value)
        else:
            out.append((key, str(value)))
    return out


def parse_rate_limit(header: str | None) -> dict[str, dict[str, int]]:
    """Parse ``RateLimit: "catalog";r=58;t=2, "list";r=18;t=3``."""
    result: dict[str, dict[str, int]] = {}
    if not header:
        return result
    for item in header.split(","):
        parts = [p.strip() for p in item.split(";") if p.strip()]
        if not parts:
            continue
        name = parts[0].strip('"')
        values: dict[str, int] = {}
        for part in parts[1:]:
            k, _, v = part.partition("=")
            with contextlib.suppress(ValueError):
                values[k] = int(v)
        result[name] = values
    return result


def backoff_delay(attempt: int, response: httpx.Response | None, base: float) -> float:
    """Exponential backoff with jitter, never shorter than ``Retry-After``."""
    delay = base * (2**attempt)
    if response is not None:
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            with contextlib.suppress(ValueError):
                delay = max(delay, float(retry_after))
    return delay + random.uniform(0, base)


@dataclass
class _CacheEntry:
    etag: str | None
    expires_at: float
    response: httpx.Response


class ResponseCache:
    """Small LRU cache honouring ``Cache-Control: max-age`` and ``ETag``.

    Fresh entries are reused without a request; stale ones are revalidated with
    ``If-None-Match`` (a 304 costs almost nothing).
    """

    def __init__(self, max_entries: int = 256) -> None:
        """Keep at most ``max_entries`` responses, evicting the least recently used."""
        self.max_entries = max_entries
        self._data: OrderedDict[str, _CacheEntry] = OrderedDict()

    def get(self, key: str) -> _CacheEntry | None:
        """The entry stored under ``key`` (fresh or stale), or ``None``."""
        entry = self._data.get(key)
        if entry is not None:
            self._data.move_to_end(key)
        return entry

    def store(self, key: str, response: httpx.Response) -> None:
        """Store ``response`` if its headers allow caching (``max-age`` or ``ETag``)."""
        freshness = _freshness(response.headers)
        if freshness is None:
            return
        etag, max_age = freshness
        self._data[key] = _CacheEntry(etag, time.monotonic() + max_age, response)
        self._data.move_to_end(key)
        while len(self._data) > self.max_entries:
            self._data.popitem(last=False)

    def refresh(self, key: str, response_304: httpx.Response) -> httpx.Response | None:
        """Handle a ``304 Not Modified``: keep the stored body, renew its freshness."""
        entry = self._data.get(key)
        if entry is None:
            return None
        freshness = _freshness(response_304.headers)
        if freshness is not None:
            etag, max_age = freshness
            entry.etag = etag or entry.etag
            entry.expires_at = time.monotonic() + max_age
        return entry.response

    def clear(self) -> None:
        """Drop every cached response."""
        self._data.clear()


def _freshness(headers: httpx.Headers) -> tuple[str | None, int] | None:
    """``(etag, max_age)`` if the response may be cached, else ``None``."""
    cache_control = headers.get("Cache-Control", "")
    if "no-store" in cache_control:
        return None
    max_age = 0
    for directive in cache_control.split(","):
        name, _, value = directive.strip().partition("=")
        if name == "max-age":
            with contextlib.suppress(ValueError):
                max_age = int(value)
    etag = headers.get("ETag")
    if not max_age and not etag:
        return None
    return etag, max_age


def cache_key(path: str, params: list[tuple[str, str]]) -> str:
    """Cache key of a request: its path with the encoded query string."""
    return str(httpx.URL(path, params=params))
