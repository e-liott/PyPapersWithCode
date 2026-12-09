"""A few checks against the real API. Run with ``pytest -m live``."""

from __future__ import annotations

import pytest

from paperswithcode import NotFoundError, PapersWithCode

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def pwc():
    with PapersWithCode() as client:
        yield client


def test_health(pwc):
    assert pwc.health()["status"] == "healthy"


def test_paper(pwc):
    paper = pwc.papers.get("1706.03762", include_resources=True)
    assert paper.title == "Attention Is All You Need"
    assert paper.repositories is not None


def test_search(pwc):
    page = pwc.papers.search("attention is all you need", page_size=3)
    assert any(p.arxiv_id == "1706.03762" for p in page)


def test_leaderboard(pwc):
    rows = pwc.leaderboard("imagenet-1k", "image-classification", metric="Accuracy", max_items=5)
    values = [r.metric_values.get("Accuracy") for r in rows]
    assert values == sorted(values, reverse=True)


def test_not_found(pwc):
    with pytest.raises(NotFoundError):
        pwc.tasks.get(999999999)
