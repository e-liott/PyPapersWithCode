"""Python client for the Papers with Code public API (https://paperswithcode.co/docs/api)."""

__version__ = "0.1.0"

from ._base import DEFAULT_BASE_URL, ResponseCache
from ._client import AsyncPapersWithCode, PapersWithCode
from .errors import (
    AmbiguousAuthorError,
    APIError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    PwCError,
    RateLimitError,
    ServerError,
    ValidationError,
)
from .models import (
    Dataset,
    Evaluation,
    EvaluationPage,
    LeaderboardMetric,
    LeaderboardMetrics,
    Page,
    Paper,
    PaperPage,
    PaperSummary,
    PaperText,
    PublicPaperMetadata,
    Task,
    TrendingPaper,
)

__all__ = [
    "DEFAULT_BASE_URL",
    "APIError",
    "AmbiguousAuthorError",
    "AsyncPapersWithCode",
    "BadRequestError",
    "ConflictError",
    "Dataset",
    "Evaluation",
    "EvaluationPage",
    "LeaderboardMetric",
    "LeaderboardMetrics",
    "NotFoundError",
    "Page",
    "Paper",
    "PaperPage",
    "PaperSummary",
    "PaperText",
    "PapersWithCode",
    "PublicPaperMetadata",
    "PwCError",
    "RateLimitError",
    "ResponseCache",
    "ServerError",
    "Task",
    "TrendingPaper",
    "ValidationError",
    "__version__",
]
