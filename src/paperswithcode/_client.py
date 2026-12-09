"""Sync and async clients."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from typing import Any, TypeVar

import httpx

from ._base import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    RETRYABLE_STATUS,
    ResponseCache,
    backoff_delay,
    cache_key,
    encode_params,
    parse_rate_limit,
)
from ._resources import Datasets, Evaluations, Papers, Tasks
from .errors import APIError, NotFoundError, error_from_response
from .models import Evaluation, LeaderboardMetric, PaperText

T = TypeVar("T")


class _ClientCore:
    """State and helpers common to both clients."""

    def _setup(
        self,
        base_url: str,
        max_retries: int,
        backoff: float,
        cache: bool | ResponseCache,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.backoff = backoff
        if cache is True:
            self.cache: ResponseCache | None = ResponseCache()
        elif cache is False:
            self.cache = None
        else:
            self.cache = cache
        #: Last ``RateLimit`` header, parsed: ``{"catalog": {"r": 58, "t": 2}, ...}``.
        self.rate_limit: dict[str, dict[str, int]] = {}
        self.papers = Papers(self)  # type: ignore[arg-type]
        self.tasks = Tasks(self)  # type: ignore[arg-type]
        self.datasets = Datasets(self)  # type: ignore[arg-type]
        self.evaluations = Evaluations(self)  # type: ignore[arg-type]

    @staticmethod
    def _default_headers(user_agent: str | None) -> dict[str, str]:
        return {"User-Agent": user_agent or DEFAULT_USER_AGENT, "Accept": "application/json"}

    def _prepare(self, method: str, path: str, params: Mapping[str, Any]):
        encoded = encode_params(params)
        key = cache_key(path, encoded)
        headers: dict[str, str] = {}
        entry = self.cache.get(key) if (self.cache and method == "GET") else None
        if entry is not None:
            if entry.expires_at > time.monotonic():
                return encoded, key, headers, entry.response
            if entry.etag:
                headers["If-None-Match"] = entry.etag
        return encoded, key, headers, None

    def _finish(
        self,
        method: str,
        key: str,
        response: httpx.Response,
        parse: Callable[[Any], T] | None,
        text: bool,
    ):
        if response.headers.get("RateLimit"):
            self.rate_limit = parse_rate_limit(response.headers.get("RateLimit"))
        if method == "HEAD":
            if response.status_code == 404:
                return False
            if response.is_success:
                return True
            raise error_from_response(response)
        if response.status_code == 304 and self.cache is not None:
            cached = self.cache.refresh(key, response)
            if cached is not None:
                response = cached
        if not response.is_success:
            raise error_from_response(response)
        if self.cache is not None and not text:
            self.cache.store(key, response)
        if text:
            h = response.headers
            next_offset = h.get("X-PwC-Next-Offset")
            return PaperText(
                text=response.text,
                truncated=h.get("X-PwC-Truncated") == "1",
                next_offset=int(next_offset) if next_offset else None,
                content_version=h.get("X-PwC-Content-Version"),
            )
        data = response.json()
        return parse(data) if parse else data

    @staticmethod
    def _next_params(params: dict[str, Any], page: Any) -> dict[str, Any] | None:
        if getattr(page, "next_cursor", None):
            return {**params, "cursor": page.next_cursor, "page": None}
        if page.next_page:
            return {**params, "page": page.next_page}
        return None

    @staticmethod
    def _should_retry(attempt: int, max_retries: int, response: httpx.Response | None) -> bool:
        if attempt >= max_retries:
            return False
        return response is None or response.status_code in RETRYABLE_STATUS

    @staticmethod
    def _leaderboard_sort(evals: list[Evaluation], metric: LeaderboardMetric | None) -> list[Evaluation]:
        if metric is None:
            return evals
        name = metric.metric_name
        ranked = [e for e in evals if e.metric_values.get(name) is not None]
        missing = [e for e in evals if e.metric_values.get(name) is None]
        ranked.sort(key=lambda e: e.metric_values[name] or 0.0, reverse=metric.higher_is_better is not False)
        return ranked + missing


class PapersWithCode(_ClientCore):
    """Synchronous client for the Papers with Code API.

    >>> from paperswithcode import PapersWithCode
    >>> with PapersWithCode() as pwc:
    ...     for p in pwc.papers.search("attention is all you need", page_size=3):
    ...         print(p.arxiv_id, p.title)

    Args:
        base_url: API root, ``https://paperswithcode.co/api/v1`` by default.
        timeout: Request timeout in seconds.
        max_retries: Retries on 429 / 5xx / network errors (honours ``Retry-After``).
        backoff: Base delay in seconds for exponential backoff.
        cache: In-memory ETag / ``max-age`` cache (``True`` by default).
        user_agent: Custom ``User-Agent``.
        http_client: Bring your own ``httpx.Client`` (proxies, transports...).
    """

    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 3,
        backoff: float = 1.0,
        cache: bool | ResponseCache = True,
        user_agent: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._setup(base_url, max_retries, backoff, cache)
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(
            timeout=timeout, headers=self._default_headers(user_agent), follow_redirects=True
        )

    # -- lifecycle ---------------------------------------------------------- #

    def close(self) -> None:
        """Close the underlying HTTP client (unless it was passed in as ``http_client``)."""
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> PapersWithCode:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- low level ------------------------------------------------------------ #

    def _send(self, method: str, url: str, params, headers) -> httpx.Response:
        attempt = 0
        while True:
            response: httpx.Response | None = None
            try:
                response = self._http.request(method, url, params=params, headers=headers)
            except httpx.TransportError:
                if not self._should_retry(attempt, self.max_retries, None):
                    raise
            if response is not None and not self._should_retry(attempt, self.max_retries, response):
                return response
            time.sleep(backoff_delay(attempt, response, self.backoff))
            attempt += 1

    def _request(
        self,
        path: str,
        params: Mapping[str, Any],
        parse: Callable[[Any], T] | None,
        *,
        method: str = "GET",
        text: bool = False,
    ):
        encoded, key, headers, cached = self._prepare(method, path, params)
        if cached is not None:
            return self._finish(method, key, cached, parse, text)
        response = self._send(method, self.base_url + path, encoded, headers)
        return self._finish(method, key, response, parse, text)

    def _paginate(
        self,
        path: str,
        params: dict[str, Any],
        parse: Callable[[Any], Any],
        max_items: int | None,
    ) -> Iterator[Any]:
        seen = 0
        next_params: dict[str, Any] | None = dict(params)
        while next_params is not None:
            page = self._request(path, next_params, parse)
            for item in page.results:
                yield item
                seen += 1
                if max_items is not None and seen >= max_items:
                    return
            next_params = self._next_params(next_params, page)

    def _read_all(self, path: str, chunk_size: int) -> str:
        parts: list[str] = []
        offset, version = 0, None
        while True:
            chunk: PaperText = self._request(
                path,
                {"offset": offset, "limit": chunk_size, "content_version": version},
                None,
                text=True,
            )
            parts.append(chunk.text)
            if not chunk.truncated or chunk.next_offset is None:
                return "".join(parts)
            offset, version = chunk.next_offset, chunk.content_version

    # -- high level helpers --------------------------------------------------- #

    def health(self) -> dict[str, Any]:
        """``GET /health`` (outside ``/api/v1``). ``status`` should be ``"healthy"``."""
        root = str(httpx.URL(self.base_url).copy_with(path="/health"))
        response = self._send("GET", root, None, {})
        if not response.is_success:
            raise error_from_response(response)
        return response.json()

    def leaderboard(
        self,
        dataset: str | int,
        task: str | int,
        *,
        metric: str | None = None,
        max_items: int | None = 100,
    ) -> list[Evaluation]:
        """Evaluations of a (dataset, task) leaderboard, best first.

        ``dataset`` and ``task`` may be slugs or IDs. With ``metric``, rows are
        sorted on that metric using its direction (higher/lower is better);
        otherwise the API's ``best_rank`` order is kept.
        """
        ds = self.datasets.get(dataset)
        tk = self.tasks.get(task)
        chosen = self._pick_metric(self.datasets.metrics(ds.id, tk.id).metrics, metric)
        evals = list(
            self.evaluations.iter(dataset_id=ds.id, task_id=tk.id, ordering="best_rank", max_items=max_items)
        )
        return self._leaderboard_sort(evals, chosen)

    @staticmethod
    def _pick_metric(metrics: list[LeaderboardMetric], name: str | None) -> LeaderboardMetric | None:
        if name is None:
            return None
        for m in metrics:
            if m.metric_name.lower() == name.lower():
                return m
        available = ", ".join(m.metric_name for m in metrics)
        raise NotFoundError(404, "metric_not_found", f"Metric {name!r} not in leaderboard ({available})")


class AsyncPapersWithCode(_ClientCore):
    """Asynchronous client; same API as :class:`PapersWithCode` with ``await``.

    >>> async with AsyncPapersWithCode() as pwc:
    ...     page = await pwc.papers.search("diffusion")
    ...     async for task in pwc.tasks.iter(q="segmentation", max_items=20):
    ...         ...
    """

    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 3,
        backoff: float = 1.0,
        cache: bool | ResponseCache = True,
        user_agent: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._setup(base_url, max_retries, backoff, cache)
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient(
            timeout=timeout, headers=self._default_headers(user_agent), follow_redirects=True
        )

    async def aclose(self) -> None:
        """Close the underlying HTTP client (unless it was passed in as ``http_client``)."""
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> AsyncPapersWithCode:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def _send(self, method: str, url: str, params, headers) -> httpx.Response:
        attempt = 0
        while True:
            response: httpx.Response | None = None
            try:
                response = await self._http.request(method, url, params=params, headers=headers)
            except httpx.TransportError:
                if not self._should_retry(attempt, self.max_retries, None):
                    raise
            if response is not None and not self._should_retry(attempt, self.max_retries, response):
                return response
            await asyncio.sleep(backoff_delay(attempt, response, self.backoff))
            attempt += 1

    async def _request(
        self,
        path: str,
        params: Mapping[str, Any],
        parse: Callable[[Any], T] | None,
        *,
        method: str = "GET",
        text: bool = False,
    ):
        encoded, key, headers, cached = self._prepare(method, path, params)
        if cached is not None:
            return self._finish(method, key, cached, parse, text)
        response = await self._send(method, self.base_url + path, encoded, headers)
        return self._finish(method, key, response, parse, text)

    async def _paginate(
        self,
        path: str,
        params: dict[str, Any],
        parse: Callable[[Any], Any],
        max_items: int | None,
    ) -> AsyncIterator[Any]:
        seen = 0
        next_params: dict[str, Any] | None = dict(params)
        while next_params is not None:
            page = await self._request(path, next_params, parse)
            for item in page.results:
                yield item
                seen += 1
                if max_items is not None and seen >= max_items:
                    return
            next_params = self._next_params(next_params, page)

    async def _read_all(self, path: str, chunk_size: int) -> str:
        parts: list[str] = []
        offset, version = 0, None
        while True:
            chunk: PaperText = await self._request(
                path,
                {"offset": offset, "limit": chunk_size, "content_version": version},
                None,
                text=True,
            )
            parts.append(chunk.text)
            if not chunk.truncated or chunk.next_offset is None:
                return "".join(parts)
            offset, version = chunk.next_offset, chunk.content_version

    async def health(self) -> dict[str, Any]:
        """``GET /health`` (outside ``/api/v1``). ``status`` should be ``"healthy"``."""
        root = str(httpx.URL(self.base_url).copy_with(path="/health"))
        response = await self._send("GET", root, None, {})
        if not response.is_success:
            raise error_from_response(response)
        return response.json()

    async def leaderboard(
        self,
        dataset: str | int,
        task: str | int,
        *,
        metric: str | None = None,
        max_items: int | None = 100,
    ) -> list[Evaluation]:
        """Evaluations of a (dataset, task) leaderboard, best first.

        ``dataset`` and ``task`` may be slugs or IDs. With ``metric``, rows are
        sorted on that metric using its direction (higher/lower is better);
        otherwise the API's ``best_rank`` order is kept.
        """
        # Sequential on purpose: the API asks clients not to send parallel requests.
        ds = await self.datasets.get(dataset)
        tk = await self.tasks.get(task)
        metrics = await self.datasets.metrics(ds.id, tk.id)
        chosen = PapersWithCode._pick_metric(metrics.metrics, metric)
        evals = [
            e
            async for e in self.evaluations.iter(
                dataset_id=ds.id, task_id=tk.id, ordering="best_rank", max_items=max_items
            )
        ]
        return self._leaderboard_sort(evals, chosen)


__all__ = ["APIError", "AsyncPapersWithCode", "PapersWithCode"]
