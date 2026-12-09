"""Pydantic models for the Papers with Code public API (v1, beta).

Every model accepts unknown fields (``extra="allow"``) so that new fields added
by the API do not break parsing; they stay reachable as attributes and in
``model_dump()``.

Paper models make all fields optional because ``fields=`` projections on
``/papers/`` and ``/papers/search`` may drop any of them.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


# --------------------------------------------------------------------------- #
# Pagination
# --------------------------------------------------------------------------- #


class Page(_Model, Generic[T]):
    """A page of results. ``count`` is ``None`` for relevance-ranked search."""

    results: list[T] = Field(default_factory=list)
    count: int | None = None
    next_page: int | None = None
    previous_page: int | None = None
    next_cursor: str | None = None
    applied_filters: dict[str, Any] | None = None

    def __iter__(self):  # type: ignore[override]
        return iter(self.results)

    def __len__(self) -> int:
        return len(self.results)

    def __getitem__(self, i: int) -> T:
        return self.results[i]


# --------------------------------------------------------------------------- #
# Small nested objects
# --------------------------------------------------------------------------- #


class AuthorLink(_Model):
    """An author of a paper, with their catalog ID and Hugging Face profile when known."""

    id: str | None = None
    name: str
    hf_username: str | None = None
    hf_avatar_url: str | None = None


class AppliedAuthorFilter(_Model):
    """The author an author filter resolved to, as echoed in ``applied_filters``."""

    id: str
    name: str
    hf_username: str | None = None


class TaskSummary(_Model):
    """Compact task reference embedded in papers and feeds."""

    id: str
    name: str
    slug: str | None = None


class MethodSummary(_Model):
    """A method (architecture, technique...) used or introduced by a paper."""

    id: str
    name: str
    slug: str | None = None
    introduced_year: int | None = None
    source_paper_id: str | None = None
    source_url: str | None = None
    source_title: str | None = None
    code_snippet_url: str | None = None


class BenchmarkSummary(_Model):
    """A benchmark dataset introduced by a paper."""

    id: str
    name: str
    slug: str | None = None
    full_name: str | None = None
    introduced_year: int | None = None


class FrameworkSummary(_Model):
    """A software framework introduced by a paper."""

    id: str
    slug: str
    name: str


class OrganizationSummary(_Model):
    """An organization (lab, company, university) affiliated with a paper."""

    id: str
    name: str
    slug: str
    logo_url: str | None = None
    source: str | None = None
    added_by_hf_username: str | None = None


class LeaderboardRankSummary(_Model):
    """A paper's best rank on one leaderboard."""

    evaluation_id: str
    dataset_name: str
    dataset_slug: str | None = None
    best_rank: int
    best_metric: str | None = None
    task_slug: str | None = None


class RelatedPaperSummary(_Model):
    """A predecessor or successor of a paper."""

    id: str
    title: str
    arxiv_id: str | None = None
    source: str | None = None
    source_url: str | None = None
    published: dt.date | None = None
    route_identifier: str | None = None


class Repository(_Model):
    """A code repository linked to a paper."""

    id: str
    url: str
    owner: str | None = None
    name: str | None = None
    num_stars: int = 0
    is_official: bool = False
    source: str | None = None
    trending_score: float | None = None
    trending_score_updated_at: dt.datetime | None = None
    created_at: dt.date | None = None
    updated_at: dt.date | None = None


class ProjectPage(_Model):
    """A project page linked to a paper."""

    id: str
    url: str
    is_official: bool = False
    source: str | None = None
    created_at: dt.date | None = None
    updated_at: dt.date | None = None


class HfArtifactSummary(_Model):
    """Counts of Hugging Face models, datasets and Spaces linked to a paper."""

    model_count: int = 0
    dataset_count: int = 0
    space_count: int = 0
    best_kind: str | None = None
    best_count: int = 0
    best_url: str | None = None


class LinkedHfArtifacts(_Model):
    """IDs of the Hugging Face models, datasets and Spaces linked to a paper."""

    models: list[str] = Field(default_factory=list)
    datasets: list[str] = Field(default_factory=list)
    spaces: list[str] = Field(default_factory=list)


class XThread(_Model):
    """A post on X (Twitter) discussing a paper."""

    url: str
    tweet_id: str
    author_name: str
    author_handle: str
    author_avatar_url: str | None = None
    text: str
    posted_at: dt.datetime | None = None
    like_count: int | None = None
    reply_count: int | None = None
    media_url: str | None = None
    media_type: str | None = None
    video_url: str | None = None
    fetched_at: dt.datetime | None = None


class AbstractMentionPreview(_Model):
    """Hover preview of an entity mentioned in an abstract."""

    name: str
    description: str | None = None
    image_url: str | None = None
    count: int | None = None
    detail: str | None = None


class AbstractMention(_Model):
    """An entity (task, method, dataset...) mentioned in an abstract, with its character span."""

    start: int
    end: int
    surface: str
    entity_type: str
    slug: str
    name: str
    preview: AbstractMentionPreview | None = None


# --------------------------------------------------------------------------- #
# Papers
# --------------------------------------------------------------------------- #

BASE_SITE_URL = "https://paperswithcode.co"


class PaperSummary(_Model):
    """Compact paper record returned by search and ``/papers/recent``."""

    id: str | None = None
    title: str | None = None
    arxiv_id: str | None = None
    source: str | None = None
    source_url: str | None = None
    authors: list[str] | None = None
    published: dt.date | None = None
    url_abs: str | None = None
    citation_count: int | None = None
    thumbnail_url: str | None = None
    has_official_implementation: bool | None = None
    code_repository_count: int | None = None

    @property
    def thumbnail_absolute_url(self) -> str | None:
        """``thumbnail_url`` is relative to the site root; this makes it absolute."""
        if not self.thumbnail_url:
            return None
        if self.thumbnail_url.startswith("http"):
            return self.thumbnail_url
        return BASE_SITE_URL + self.thumbnail_url


class Paper(PaperSummary):
    """Full paper record (``/papers/`` and ``/papers/{id}``).

    ``repositories`` and ``project_pages`` are ``None`` unless the request set
    ``include_resources=True``; relations such as ``predecessor_papers`` are
    only loaded on paper detail.
    """

    abstract: str | None = None
    author_links: list[AuthorLink] | None = None
    conference: str | None = None
    conference_url_abs: str | None = None
    conference_url_pdf: str | None = None
    proceeding: str | None = None
    conference_slug: str | None = None
    conference_name: str | None = None
    conference_award: str | None = None
    url_pdf: str | None = None
    version: str | None = None
    is_latest_version: bool | None = None
    trending_rank: int | None = None
    semantic_scholar_id: str | None = None
    citation_updated_at: dt.datetime | None = None
    primary_category: str | None = None
    all_categories: list[str] | None = None
    urls_extracted: bool | None = None
    tldr: str | None = None
    num_pages: int | None = None
    document_type: str | None = None
    suggested_questions: list[str] | None = None
    evaluated_benchmarks: list[str] | None = None
    page_title: str | None = None
    hf_models: list[str] | None = None
    hf_datasets: list[str] | None = None
    hf_spaces: list[str] | None = None
    hf_artifact_summary: HfArtifactSummary | None = None
    linked_hf_artifacts: LinkedHfArtifacts | None = None
    repositories: list[Repository] | None = None
    project_pages: list[ProjectPage] | None = None
    x_threads: list[XThread] | None = None
    abstract_mentions: list[AbstractMention] | None = None
    tasks: list[TaskSummary] | None = None
    methods: list[MethodSummary] | None = None
    introduced_benchmarks: list[BenchmarkSummary] | None = None
    introduced_frameworks: list[FrameworkSummary] | None = None
    predecessor_papers: list[RelatedPaperSummary] | None = None
    successor_papers: list[RelatedPaperSummary] | None = None
    organizations: list[OrganizationSummary] | None = None
    leaderboard_ranks: list[LeaderboardRankSummary] | None = None


class PaperFeedScope(_Model):
    """Context of a ``/papers/`` feed scoped to a repository or framework."""

    kind: str
    repository: str | None = None
    framework_slug: str | None = None
    framework_name: str | None = None
    github_url: str | None = None
    num_stars: int | None = None
    introducing_paper_arxiv_id: str | None = None
    recommended_tasks: list[TaskSummary] = Field(default_factory=list)


class PaperPage(Page[Paper]):
    """A page of :class:`Paper` from ``/papers/``, with the feed ``scope`` if any."""

    scope: PaperFeedScope | None = None


class TrendingRepository(_Model):
    """The GitHub repository behind a trending paper."""

    id: str
    url: str
    owner: str | None = None
    name: str | None = None
    num_stars: int = 0


class TrendingScore(_Model):
    """GitHub star velocity used to rank trending papers."""

    velocity_24h: float
    trending_score: float
    stars_gained_24h: int


class TrendingTask(_Model):
    """Task reference embedded in a trending paper."""

    name: str
    slug: str | None = None


class TrendingPaper(_Model):
    """Entry from ``/papers/trending`` (ranked by GitHub star velocity)."""

    id: str
    paper_id: str
    arxiv_id: str | None = None
    source: str | None = None
    source_url: str | None = None
    title: str
    abstract: str | None = None
    authors: list[str] = Field(default_factory=list)
    published: dt.date | None = None
    date_published: dt.date | None = None
    thumbnail_url: str | None = None
    tasks: list[TrendingTask] = Field(default_factory=list)
    repository: TrendingRepository
    trending: TrendingScore
    paper_age_days: float | None = None
    has_official_implementation: bool = False
    code_repository_count: int = 0


class PublicPaperLink(_Model):
    """A place where a paper can be read (arXiv, publisher, Hugging Face...)."""

    label: str
    url: str
    kind: str


class PublicPaperMetadata(_Model):
    """Metadata for any paper, in the catalog or not (arXiv / Crossref / HF)."""

    in_catalog: bool
    catalog_id: str | None = None
    catalog_url: str | None = None
    metadata_source: str
    note: str
    id: str
    arxiv_id: str | None = None
    doi: str | None = None
    title: str
    authors: list[str] = Field(default_factory=list)
    abstract: str | None = None
    published: str | None = None
    url: str | None = None
    pdf_url: str | None = None
    hf_url: str | None = None
    repositories: list[str] = Field(default_factory=list)
    project_pages: list[str] = Field(default_factory=list)
    available_at: list[PublicPaperLink] = Field(default_factory=list)


class PaperText(_Model):
    """A chunk (or the whole) of a paper's Markdown full text."""

    text: str
    truncated: bool = False
    next_offset: int | None = None
    content_version: str | None = None

    def __str__(self) -> str:
        return self.text


# --------------------------------------------------------------------------- #
# Tasks
# --------------------------------------------------------------------------- #


class Task(_Model):
    """A research task (e.g. image classification), from ``/tasks/``."""

    id: str
    name: str
    description: str | None = None
    research_trends: list[str] = Field(default_factory=list)
    slug: str | None = None
    keywords: str | None = None
    parent_id: str | None = None
    area_id: str | None = None
    level: int = 0
    paper_count: int | None = None
    benchmark_count: int | None = None
    evaluation_count: int | None = None
    image_url: str | None = None
    image_credit: str | None = None
    created_at: dt.datetime | None = None
    updated_at: dt.datetime | None = None


# --------------------------------------------------------------------------- #
# Datasets & leaderboards
# --------------------------------------------------------------------------- #


class DatasetLeaderboardSummary(_Model):
    """Best result on a dataset for one task (top of its leaderboard)."""

    task_id: str
    task_slug: str | None = None
    metric: str
    value: str | int | float
    model_name: str
    evaluation_id: str


class IntroducingPaper(_Model):
    """The paper that introduced a dataset."""

    id: str
    arxiv_id: str | None = None
    title: str
    published: dt.date | None = None


class Dataset(_Model):
    """A dataset / benchmark, from ``/datasets/``."""

    id: str
    name: str
    slug: str | None = None
    full_name: str | None = None
    description: str | None = None
    url: str | None = None
    hf_url: str | None = None
    short_description: str | None = None
    homepage: str | None = None
    parent_dataset_id: str | None = None
    variant_type: str | None = None
    split_name: str | None = None
    image_url: str | None = None
    thumbnail_url: str | None = None
    verified_image_url: str | None = None
    introducing_paper_id: str | None = None
    introducing_paper_title: str | None = None
    paper_url: str | None = None
    license_name: str | None = None
    license_url: str | None = None
    introduced_year: int | None = None
    introduced_date: dt.date | None = None
    modalities: list[str] | None = None
    languages: list[str] | None = None
    variants: list[str] | None = None
    num_papers: int | None = None
    warning: str | None = None
    pwc_url: str | None = None
    paper_count: int | None = None
    task_count: int | None = None
    supports_harness: bool = False
    best_model_name: str | None = None
    best_paper_route: str | None = None
    best_paper_title: str | None = None
    best_code_url: str | None = None
    leaderboard_summary: DatasetLeaderboardSummary | None = None
    allowed_metrics: list[str] | None = None
    introducing_paper: IntroducingPaper | None = None
    catalog_url: str | None = None


class LeaderboardMetric(_Model):
    """A metric of a (dataset, task) leaderboard and its direction."""

    metric_id: str
    metric_name: str
    metric_direction: Literal["higher_is_better", "lower_is_better"] | str | None = None
    created_at: dt.datetime | None = None

    @property
    def higher_is_better(self) -> bool | None:
        """``True``/``False`` from ``metric_direction``, ``None`` when unknown."""
        if self.metric_direction == "higher_is_better":
            return True
        if self.metric_direction == "lower_is_better":
            return False
        return None


class LeaderboardMetrics(_Model):
    """Metrics of a (dataset, task) leaderboard, from ``/datasets/{id}/tasks/{id}/metrics``."""

    task_id: str
    dataset_id: str
    task_name: str
    dataset_name: str
    supports_harness: bool = False
    metrics: list[LeaderboardMetric] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Evaluations
# --------------------------------------------------------------------------- #


class Evaluation(_Model):
    """A score a paper reports on a dataset for a task.

    ``metrics`` holds values as reported (strings); ``metric_values`` holds the
    same metrics as numbers, or ``None`` where a value is not a plain number.
    """

    id: str
    paper_id: str
    task_id: str
    dataset_id: str
    model_name: str | None = None
    harness: str | None = None
    methodology: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    metric_values: dict[str, float | None] = Field(default_factory=dict)
    uses_additional_data: bool = False
    is_open: bool = False
    best_rank: int | None = None
    best_metric: str | None = None
    evaluated_on: dt.date | None = None
    external_source_url: str | None = None
    source_url: str | None = None
    external: bool = False
    is_external: bool = False
    num_parameters: int | None = None
    hf_model_url: str | None = None
    created_at: dt.datetime | None = None
    updated_at: dt.datetime | None = None
    paper_title: str | None = None
    paper_arxiv_id: str | None = None
    paper_published_date: str | None = None
    code_url: str | None = None
    result_url: str | None = None
    task_name: str | None = None
    task_slug: str | None = None
    dataset_name: str | None = None
    dataset_slug: str | None = None


class EvaluationPage(Page[Evaluation]):
    """A page of :class:`Evaluation`, with parameter-count coverage of the results."""

    parameter_coverage_known: int | None = None
    parameter_coverage_total: int | None = None


__all__ = [
    "AbstractMention",
    "AbstractMentionPreview",
    "AppliedAuthorFilter",
    "AuthorLink",
    "BenchmarkSummary",
    "Dataset",
    "DatasetLeaderboardSummary",
    "Evaluation",
    "EvaluationPage",
    "FrameworkSummary",
    "HfArtifactSummary",
    "IntroducingPaper",
    "LeaderboardMetric",
    "LeaderboardMetrics",
    "LeaderboardRankSummary",
    "LinkedHfArtifacts",
    "MethodSummary",
    "OrganizationSummary",
    "Page",
    "Paper",
    "PaperFeedScope",
    "PaperPage",
    "PaperSummary",
    "PaperText",
    "ProjectPage",
    "PublicPaperLink",
    "PublicPaperMetadata",
    "RelatedPaperSummary",
    "Repository",
    "Task",
    "TaskSummary",
    "TrendingPaper",
    "TrendingRepository",
    "TrendingScore",
    "TrendingTask",
    "XThread",
]
