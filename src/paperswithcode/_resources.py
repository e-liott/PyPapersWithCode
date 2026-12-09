"""Endpoint groups (``client.papers``, ``client.tasks``...).

Each method only *describes* a request and hands it to the owning client's
``_request``. With the sync client that returns the parsed result; with the
async client it returns an awaitable. One implementation serves both.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal
from urllib.parse import quote

from pydantic import TypeAdapter

from .models import (
    Dataset,
    Evaluation,
    EvaluationPage,
    LeaderboardMetrics,
    Page,
    Paper,
    PaperPage,
    PaperSummary,
    PublicPaperMetadata,
    Task,
    TrendingPaper,
)

if TYPE_CHECKING:  # pragma: no cover
    from ._client import AsyncPapersWithCode, PapersWithCode

DateLike = dt.date | str
Fields = str | Sequence[str]

_paper_summaries = TypeAdapter(list[PaperSummary])
_trending = TypeAdapter(list[TrendingPaper])
_paper_summary_page = TypeAdapter(Page[PaperSummary])
_task_page = TypeAdapter(Page[Task])
_dataset_page = TypeAdapter(Page[Dataset])


def _seg(value: Any) -> str:
    """Encode one path segment (arXiv legacy IDs and URLs contain '/')."""
    return quote(str(value), safe="")


class _Resource:
    def __init__(self, client: PapersWithCode | AsyncPapersWithCode) -> None:
        self._c = client


# --------------------------------------------------------------------------- #
# Papers
# --------------------------------------------------------------------------- #


class Papers(_Resource):
    """``/papers/...`` and ``/research/papers/{id}/read``."""

    def list(
        self,
        *,
        page: int | None = None,
        page_size: int | None = None,
        search: str | None = None,
        conference: str | None = None,
        task: str | int | None = None,
        method: str | int | None = None,
        organization: str | int | None = None,
        author: str | int | Sequence[str | int] | None = None,
        framework: str | int | None = None,
        repository: str | None = None,
        source: Literal["arxiv", "external"] | None = None,
        start_date: DateLike | None = None,
        end_date: DateLike | None = None,
        order_by: Literal["trending", "date_published", "citation_count"] | None = None,
        order_dir: Literal["asc", "desc"] | None = None,
        cursor: str | None = None,
        latest_only: bool | None = None,
        include_resources: bool | None = None,
        has_code: bool | None = None,
        has_official_implementation: bool | None = None,
        has_hf_artifacts: bool | None = None,
        fields: Fields | None = None,
    ):
        """List papers (``GET /papers/``) → :class:`PaperPage`.

        Note: the default ``order_by="trending"`` without any filter only lists
        papers with a trending score from the last 24 hours. Use
        ``order_by="date_published"`` to cover the whole catalog.
        """
        params = _locals_to_params(locals())
        return self._c._request("/papers/", params, PaperPage.model_validate)

    def iter(self, *, max_items: int | None = None, **filters: Any):
        """Iterate over every paper matching ``filters`` (same as :meth:`list`).

        Follows ``next_cursor`` when the API provides one (``order_by`` =
        ``date_published`` or ``citation_count``), which goes past the 100-page
        limit of ``next_page``.
        """
        return self._c._paginate("/papers/", filters, PaperPage.model_validate, max_items)

    def search(
        self,
        q: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        mode: Literal["keyword", "semantic", "hybrid"] | None = None,
        source: Literal["arxiv", "external"] | None = None,
        has_official_implementation: bool | None = None,
        start_date: DateLike | None = None,
        end_date: DateLike | None = None,
        fields: Fields | None = None,
    ):
        """Relevance-ranked search on titles, abstracts and arXiv IDs → ``Page[PaperSummary]``.

        ``count`` is always ``None``; the API stops at page 100.
        """
        params = _locals_to_params(locals())
        return self._c._request("/papers/search", params, _paper_summary_page.validate_python)

    def iter_search(self, q: str, *, max_items: int | None = None, **filters: Any):
        """Iterate over search results (at most 100 pages)."""
        return self._c._paginate(
            "/papers/search", {"q": q, **filters}, _paper_summary_page.validate_python, max_items
        )

    def recent(self, limit: int | None = None):
        """Most recently published papers → ``list[PaperSummary]``."""
        return self._c._request("/papers/recent", {"limit": limit}, _paper_summaries.validate_python)

    def trending(
        self,
        limit: int | None = None,
        *,
        max_age_days: int | None = None,
        min_velocity: float | None = None,
    ):
        """Papers ranked by GitHub star velocity → ``list[TrendingPaper]``."""
        params = {"limit": limit, "max_age_days": max_age_days, "min_velocity": min_velocity}
        return self._c._request("/papers/trending", params, _trending.validate_python)

    def get(self, paper_id: str | int, *, include_resources: bool | None = None):
        """Latest version of a paper by arXiv ID or catalog ID → :class:`Paper`."""
        return self._c._request(
            f"/papers/{_seg(paper_id)}",
            {"include_resources": include_resources},
            Paper.model_validate,
        )

    def get_arxiv(
        self,
        arxiv_id: str,
        *,
        version: str | None = None,
        include_resources: bool | None = None,
    ):
        """A paper by arXiv ID, optionally an exact ``version`` such as ``"v2"``."""
        return self._c._request(
            f"/papers/arxiv/{_seg(arxiv_id)}",
            {"version": version, "include_resources": include_resources},
            Paper.model_validate,
        )

    def exists(self, paper_id: str | int):
        """``True`` if the catalog holds this paper (uses a ``HEAD`` request)."""
        return self._c._request(f"/papers/{_seg(paper_id)}", {}, None, method="HEAD")

    def public_metadata(self, identifier: str):
        """Metadata for any paper, even outside the catalog → :class:`PublicPaperMetadata`.

        ``identifier`` can be an arXiv ID, arXiv/HF URL, DOI or catalog ID.
        """
        return self._c._request(
            f"/papers/{_seg(identifier)}/public-metadata", {}, PublicPaperMetadata.model_validate
        )

    def find_by_title(self, title: str):
        """Resolve an exact title on arXiv / Crossref → :class:`PublicPaperMetadata`."""
        return self._c._request(
            "/papers/public-metadata/search", {"title": title}, PublicPaperMetadata.model_validate
        )

    def read(
        self,
        paper_id: str | int,
        *,
        offset: int | None = None,
        limit: int | None = None,
        content_version: str | None = None,
    ):
        """One chunk of the paper's Markdown full text → :class:`PaperText`.

        Without arguments the first 256 KiB is returned. Use :meth:`read_all`
        to get the whole document.
        """
        params = {"offset": offset, "limit": limit, "content_version": content_version}
        return self._c._request(f"/research/papers/{_seg(paper_id)}/read", params, None, text=True)

    def read_all(self, paper_id: str | int, *, chunk_size: int = 256 * 1024):
        """The complete Markdown full text as a ``str`` (follows chunks)."""
        return self._c._read_all(f"/research/papers/{_seg(paper_id)}/read", chunk_size)


# --------------------------------------------------------------------------- #
# Tasks
# --------------------------------------------------------------------------- #

TaskOrdering = Literal[
    "name", "-name", "created_at", "-created_at", "level", "-level", "paper_count", "-paper_count"
]


class Tasks(_Resource):
    """``/tasks/...``: the research task taxonomy."""

    def list(
        self,
        *,
        q: str | None = None,
        name: str | None = None,
        area_id: int | None = None,
        parent_id: int | None = None,
        level: int | None = None,
        ordering: TaskOrdering | None = None,
        page: int | None = None,
        page_size: int | None = None,
    ):
        """List tasks → ``Page[Task]``."""
        return self._c._request("/tasks/", _locals_to_params(locals()), _task_page.validate_python)

    def iter(self, *, max_items: int | None = None, **filters: Any):
        """Iterate over every task matching ``filters`` (same as :meth:`list`)."""
        return self._c._paginate("/tasks/", filters, _task_page.validate_python, max_items)

    def get(self, task_id: str | int):
        """A task by catalog ID or slug → :class:`Task`."""
        return self._c._request(f"/tasks/{_seg(task_id)}", {}, Task.model_validate)


# --------------------------------------------------------------------------- #
# Datasets
# --------------------------------------------------------------------------- #

DatasetOrdering = Literal[
    "name", "-name", "full_name", "-full_name", "created_at", "-created_at", "paper_count", "-paper_count"
]


class Datasets(_Resource):
    """``/datasets/...``: benchmarks and their leaderboards."""

    def list(
        self,
        *,
        q: str | None = None,
        name: str | None = None,
        full_name: str | None = None,
        task: str | int | None = None,
        include_descendants: bool | None = None,
        min_eval_count: int | None = None,
        is_open: bool | None = None,
        ordering: DatasetOrdering | None = None,
        page: int | None = None,
        page_size: int | None = None,
    ):
        """List datasets → ``Page[Dataset]``."""
        return self._c._request("/datasets/", _locals_to_params(locals()), _dataset_page.validate_python)

    def iter(self, *, max_items: int | None = None, **filters: Any):
        """Iterate over every dataset matching ``filters`` (same as :meth:`list`)."""
        return self._c._paginate("/datasets/", filters, _dataset_page.validate_python, max_items)

    def get(
        self,
        dataset_id: str | int,
        *,
        include_paper: bool | None = None,
        task: str | int | None = None,
        is_open: bool | None = None,
    ):
        """A dataset by ID or slug → :class:`Dataset`.

        ``task`` embeds a leaderboard summary; ``include_paper`` embeds the
        introducing paper.
        """
        params = {"include_paper": include_paper, "task": task, "is_open": is_open}
        return self._c._request(f"/datasets/{_seg(dataset_id)}", params, Dataset.model_validate)

    def tasks(self, dataset_id: str | int):
        """Tasks that have evaluations on this dataset → ``Page[Task]``."""
        return self._c._request(f"/datasets/{_seg(dataset_id)}/tasks/", {}, _task_page.validate_python)

    def metrics(self, dataset_id: str | int, task_id: str | int):
        """Metrics of the (dataset, task) leaderboard → :class:`LeaderboardMetrics`.

        Raises :class:`~paperswithcode.NotFoundError` if the task has no leaderboard on
        the dataset.
        """
        return self._c._request(
            f"/datasets/{_seg(dataset_id)}/tasks/{_seg(task_id)}/metrics",
            {},
            LeaderboardMetrics.model_validate,
        )


# --------------------------------------------------------------------------- #
# Evaluations
# --------------------------------------------------------------------------- #

EvaluationOrdering = Literal[
    "created_at",
    "-created_at",
    "best_rank",
    "-best_rank",
    "evaluated_on",
    "-evaluated_on",
    "benchmark_popularity",
    "-benchmark_popularity",
]


class Evaluations(_Resource):
    """``/evaluations/...``: reported scores (paper × dataset × task × metric)."""

    def list(
        self,
        *,
        q: str | None = None,
        paper_id: int | str | None = None,
        task_id: int | str | None = None,
        dataset_id: int | str | None = None,
        include_descendants: bool | None = None,
        best_metric: str | None = None,
        is_open: bool | None = None,
        external: bool | None = None,
        max_parameters_exclusive: int | None = None,
        ordering: EvaluationOrdering | None = None,
        page: int | None = None,
        page_size: int | None = None,
    ):
        """List evaluations → :class:`EvaluationPage`.

        ``paper_id``, ``task_id`` and ``dataset_id`` must be numeric catalog IDs.
        """
        return self._c._request("/evaluations/", _locals_to_params(locals()), EvaluationPage.model_validate)

    def iter(self, *, max_items: int | None = None, **filters: Any):
        """Iterate over every evaluation matching ``filters`` (same as :meth:`list`)."""
        return self._c._paginate("/evaluations/", filters, EvaluationPage.model_validate, max_items)

    def get(self, evaluation_id: int | str):
        """An evaluation by ID → :class:`Evaluation`."""
        return self._c._request(f"/evaluations/{_seg(evaluation_id)}", {}, Evaluation.model_validate)


def _locals_to_params(values: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in values.items() if k != "self" and v is not None}
