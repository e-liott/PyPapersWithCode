"""Offline tests using httpx.MockTransport (no network)."""

from __future__ import annotations

import datetime as dt
import json

import httpx
import pytest

import paperswithcode._client as client_mod
from paperswithcode import (
    AmbiguousAuthorError,
    AsyncPapersWithCode,
    NotFoundError,
    PapersWithCode,
    RateLimitError,
    ValidationError,
)
from paperswithcode._base import encode_params, parse_rate_limit

PAPER = {
    "id": "755",
    "title": "Attention Is All You Need",
    "arxiv_id": "1706.03762",
    "authors": ["A. Vaswani"],
}


def make(handler, **kw) -> PapersWithCode:
    kw.setdefault("backoff", 0)
    return PapersWithCode(http_client=httpx.Client(transport=httpx.MockTransport(handler)), **kw)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(client_mod.time, "sleep", lambda s: None)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #


def test_encode_params():
    assert encode_params(
        {
            "a": None,
            "b": True,
            "c": False,
            "d": dt.date(2024, 1, 2),
            "author": ["x", 3],
            "fields": ["id", "title"],
            "q": "hi",
        }
    ) == [
        ("b", "true"),
        ("c", "false"),
        ("d", "2024-01-02"),
        ("author", "x"),
        ("author", "3"),
        ("fields", "id,title"),
        ("q", "hi"),
    ]


def test_parse_rate_limit():
    assert parse_rate_limit('"catalog";r=58;t=2, "list";r=18;t=3') == {
        "catalog": {"r": 58, "t": 2},
        "list": {"r": 18, "t": 3},
    }


# --------------------------------------------------------------------------- #
# requests & parsing
# --------------------------------------------------------------------------- #


def test_search_builds_query_and_parses():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = request.url
        return httpx.Response(
            200,
            json={"results": [PAPER], "next_page": 2, "previous_page": None},
            headers={"RateLimit": '"catalog";r=5;t=1'},
        )

    with make(handler) as c:
        page = c.papers.search("attention", page_size=5, has_official_implementation=True)
    assert seen["url"].path == "/api/v1/papers/search"
    assert dict(seen["url"].params) == {
        "q": "attention",
        "page_size": "5",
        "has_official_implementation": "true",
    }
    assert page.count is None and page.next_page == 2
    assert page[0].title == "Attention Is All You Need"
    assert c.rate_limit == {"catalog": {"r": 5, "t": 1}}


def test_path_segments_are_quoted():
    seen = []

    def handler(request):
        seen.append(request.url.raw_path)
        return httpx.Response(200, json=PAPER)

    with make(handler) as c:
        c.papers.get_arxiv("cs.DS/0610046")
    assert seen == [b"/api/v1/papers/arxiv/cs.DS%2F0610046"]


def test_unknown_fields_are_kept():
    with make(lambda r: httpx.Response(200, json={**PAPER, "brand_new": 1})) as c:
        p = c.papers.get("755")
    assert p.brand_new == 1  # type: ignore[attr-defined]


def test_exists_uses_head():
    def handler(request):
        assert request.method == "HEAD"
        return httpx.Response(200 if request.url.path.endswith("755") else 404)

    with make(handler) as c:
        assert c.papers.exists("755") is True
        assert c.papers.exists("nope") is False


# --------------------------------------------------------------------------- #
# pagination
# --------------------------------------------------------------------------- #


def test_iter_follows_next_page_and_stops():
    calls = []

    def handler(request):
        page = int(request.url.params.get("page", "1"))
        calls.append(page)
        return httpx.Response(
            200,
            json={
                "count": 5,
                "results": [{"id": str(page * 10 + i), "name": "t"} for i in range(2)],
                "next_page": page + 1 if page < 3 else None,
            },
        )

    with make(handler) as c:
        ids = [t.id for t in c.tasks.iter(q="x")]
        assert ids == ["10", "11", "20", "21", "30", "31"]
        assert [t.id for t in c.tasks.iter(max_items=3)] == ["10", "11", "20"]


def test_iter_prefers_cursor():
    seen = []

    def handler(request):
        params = dict(request.url.params)
        seen.append(params)
        if "cursor" not in params:
            return httpx.Response(
                200, json={"count": 9, "results": [PAPER], "next_page": 2, "next_cursor": "abc"}
            )
        return httpx.Response(
            200, json={"count": 9, "results": [PAPER], "next_page": None, "next_cursor": None}
        )

    with make(handler) as c:
        assert len(list(c.papers.iter(order_by="date_published"))) == 2
    assert seen[1] == {"order_by": "date_published", "cursor": "abc"}


# --------------------------------------------------------------------------- #
# errors & retries
# --------------------------------------------------------------------------- #


def test_not_found():
    body = {"detail": "Task with ID 9 not found", "code": "not_found"}
    with make(lambda r: httpx.Response(404, json=body)) as c, pytest.raises(NotFoundError) as exc:
        c.tasks.get(9)
    assert exc.value.code == "not_found"
    assert "Task with ID 9" in str(exc.value)


def test_ambiguous_author():
    body = {
        "detail": {
            "code": "ambiguous_author",
            "reference": "Wei Wang",
            "candidates": [
                {"id": "1", "name": "Wei Wang", "hf_username": "ww"},
                {"id": "2", "name": "Wei Wang"},
            ],
        },
        "code": "ambiguous_author",
    }
    with make(lambda r: httpx.Response(409, json=body)) as c, pytest.raises(AmbiguousAuthorError) as exc:
        c.papers.list(author="Wei Wang")
    assert [x["id"] for x in exc.value.candidates] == ["1", "2"]
    assert "1 (@ww), 2" in str(exc.value)


def test_invalid_fields():
    body = {
        "detail": {"code": "invalid_fields", "message": "Unknown fields: x", "allowed": ["id"]},
        "code": "invalid_fields",
    }
    with make(lambda r: httpx.Response(422, json=body)) as c, pytest.raises(ValidationError) as exc:
        c.papers.list(fields="x")
    assert exc.value.allowed == ["id"]


def test_retries_on_429_then_succeeds():
    responses = iter(
        [
            httpx.Response(
                429, headers={"Retry-After": "1"}, json={"detail": "slow down", "code": "rate_limited"}
            ),
            httpx.Response(503),
            httpx.Response(200, json=PAPER),
        ]
    )
    with make(lambda r: next(responses)) as c:
        assert c.papers.get("755").id == "755"


def test_gives_up_after_max_retries():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429, json={"detail": "x", "code": "rate_limited"})

    with make(handler, max_retries=2) as c, pytest.raises(RateLimitError):
        c.papers.get("755")
    assert len(calls) == 3


def test_does_not_retry_4xx():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(404, json={"detail": "x", "code": "not_found"})

    with make(handler) as c, pytest.raises(NotFoundError):
        c.papers.get("1")
    assert len(calls) == 1


# --------------------------------------------------------------------------- #
# cache
# --------------------------------------------------------------------------- #


def test_cache_fresh_then_revalidates_with_etag():
    calls = []

    def handler(request):
        calls.append(request.headers.get("If-None-Match"))
        if request.headers.get("If-None-Match") == 'W/"v1"':
            return httpx.Response(304, headers={"ETag": 'W/"v1"', "Cache-Control": "public, max-age=60"})
        return httpx.Response(
            200,
            content=json.dumps(PAPER).encode(),
            headers={
                "ETag": 'W/"v1"',
                "Cache-Control": "public, max-age=60",
                "Content-Type": "application/json",
            },
        )

    with make(handler) as c:
        c.papers.get("755")
        c.papers.get("755")  # fresh: no request
        assert calls == [None]
        for entry in c.cache._data.values():
            entry.expires_at = 0  # force staleness
        assert c.papers.get("755").title == PAPER["title"]
        assert calls == [None, 'W/"v1"']


def test_cache_disabled():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(200, json=PAPER, headers={"Cache-Control": "max-age=60"})

    with make(handler, cache=False) as c:
        c.papers.get("755")
        c.papers.get("755")
    assert len(calls) == 2


# --------------------------------------------------------------------------- #
# full text
# --------------------------------------------------------------------------- #


def test_read_all_follows_chunks():
    doc = "abcdefghij"

    def handler(request):
        p = request.url.params
        off, lim = int(p["offset"]), int(p["limit"])
        if off:
            assert p["content_version"] == "v1"
        chunk = doc[off : off + lim]
        more = off + lim < len(doc)
        headers = {
            "X-PwC-Truncated": "1" if more else "0",
            "X-PwC-Content-Version": "v1",
            "Content-Type": "text/plain",
        }
        if more:
            headers["X-PwC-Next-Offset"] = str(off + lim)
        return httpx.Response(200, text=chunk, headers=headers)

    with make(handler) as c:
        assert c.papers.read_all("755", chunk_size=3) == doc
        part = c.papers.read("755", offset=0, limit=4)
    assert part.text == "abcd" and part.truncated and part.next_offset == 4


# --------------------------------------------------------------------------- #
# leaderboard helper
# --------------------------------------------------------------------------- #


def _leaderboard_handler(request):
    path = request.url.path
    if path.endswith("/datasets/imagenet"):
        return httpx.Response(200, json={"id": "72", "name": "ImageNet"})
    if path.endswith("/tasks/image-classification"):
        return httpx.Response(200, json={"id": "1", "name": "Image Classification"})
    if path.endswith("/metrics"):
        return httpx.Response(
            200,
            json={
                "task_id": "1",
                "dataset_id": "72",
                "task_name": "IC",
                "dataset_name": "ImageNet",
                "metrics": [
                    {
                        "metric_id": "1",
                        "metric_name": "Error",
                        "metric_direction": "lower_is_better",
                        "created_at": None,
                    }
                ],
            },
        )
    if path.endswith("/evaluations/"):
        assert request.url.params["dataset_id"] == "72" and request.url.params["task_id"] == "1"
        rows = [
            {
                "id": str(i),
                "paper_id": "1",
                "task_id": "1",
                "dataset_id": "72",
                "metrics": {"Error": v},
                "metric_values": {"Error": v},
            }
            for i, v in enumerate([3.0, 1.0, None, 2.0])
        ]
        return httpx.Response(200, json={"count": 4, "results": rows, "next_page": None})
    return httpx.Response(404, json={"detail": path, "code": "not_found"})


def test_leaderboard_sorts_by_metric_direction():
    with make(_leaderboard_handler) as c:
        rows = c.leaderboard("imagenet", "image-classification", metric="error")
        assert [r.metric_values["Error"] for r in rows] == [1.0, 2.0, 3.0, None]
        with pytest.raises(NotFoundError):
            c.leaderboard("imagenet", "image-classification", metric="BLEU")


async def test_async_client():
    transport = httpx.MockTransport(_leaderboard_handler)
    async with AsyncPapersWithCode(http_client=httpx.AsyncClient(transport=transport)) as c:
        rows = await c.leaderboard("imagenet", "image-classification", metric="Error")
        assert rows[0].metric_values["Error"] == 1.0
        ids = [e.id async for e in c.evaluations.iter(dataset_id=72, task_id=1, max_items=2)]
        assert ids == ["0", "1"]
