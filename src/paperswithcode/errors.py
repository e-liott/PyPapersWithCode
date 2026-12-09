"""Exceptions raised by the client.

Every API error carries a stable machine-readable ``code`` (e.g. ``not_found``,
``validation_error``, ``ambiguous_author``, ``rate_limited``) and a ``detail``
(string, list of invalid parameters, or a structured object).
"""

from __future__ import annotations

from typing import Any

import httpx


class PwCError(Exception):
    """Base class for every error raised by ``paperswithcode``."""


class APIError(PwCError):
    """The API answered with a non-success HTTP status."""

    def __init__(
        self,
        status_code: int,
        code: str | None,
        detail: Any,
        response: httpx.Response | None = None,
    ) -> None:
        """Build the error from the HTTP ``status_code``, the API ``code`` and ``detail``."""
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.response = response
        super().__init__(self._format())

    def _format(self) -> str:
        detail = self.detail
        if isinstance(detail, dict):
            detail = detail.get("message") or detail.get("detail") or detail
        return f"HTTP {self.status_code} [{self.code or 'error'}]: {detail}"


class BadRequestError(APIError):
    """400."""


class NotFoundError(APIError):
    """404 (``not_found`` or a more specific code such as ``paper_not_in_catalog``)."""


class ConflictError(APIError):
    """409 (e.g. ``content_version`` of a full-text chunk no longer matches)."""


class AmbiguousAuthorError(ConflictError):
    """409 ``ambiguous_author``: the author name matches several records.

    Retry with one of ``candidates``' ``id`` or ``@hf_username``.
    """

    def _format(self) -> str:
        names = ", ".join(
            f"{c.get('id')} (@{c['hf_username']})" if c.get("hf_username") else str(c.get("id"))
            for c in self.candidates
        )
        reference = self.detail.get("reference") if isinstance(self.detail, dict) else None
        return (
            f"HTTP 409 [ambiguous_author]: {reference!r} matches {len(self.candidates)} authors; "
            f"retry with one of these IDs: {names}"
        )

    @property
    def candidates(self) -> list[dict[str, Any]]:
        """Matching authors (dicts with ``id``, ``name`` and possibly ``hf_username``)."""
        if isinstance(self.detail, dict):
            return list(self.detail.get("candidates") or [])
        return []


class ValidationError(APIError):
    """422 (``validation_error``, ``invalid_request``, ``invalid_fields``...)."""

    @property
    def allowed(self) -> list[str] | None:
        """Allowed values, when the API lists them (e.g. for ``fields``)."""
        if isinstance(self.detail, dict):
            return self.detail.get("allowed")
        return None


class RateLimitError(APIError):
    """429: traffic limit exceeded even after retries."""

    @property
    def retry_after(self) -> float | None:
        """Seconds to wait from the ``Retry-After`` header, or ``None`` if absent or invalid."""
        if self.response is None:
            return None
        value = self.response.headers.get("Retry-After")
        try:
            return float(value) if value is not None else None
        except ValueError:
            return None


class ServerError(APIError):
    """5xx: temporary server failure (raised after retries are exhausted)."""


def error_from_response(response: httpx.Response) -> APIError:
    """Turn a failed ``httpx.Response`` into the matching :class:`APIError` subclass."""
    code: str | None = None
    detail: Any = response.text
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        detail = body.get("detail", body)
        code = body.get("code")
        if code is None and isinstance(detail, dict):
            code = detail.get("code")

    status = response.status_code
    cls: type[APIError]
    if status == 400:
        cls = BadRequestError
    elif status == 404:
        cls = NotFoundError
    elif status == 409:
        cls = AmbiguousAuthorError if code == "ambiguous_author" else ConflictError
    elif status == 422:
        cls = ValidationError
    elif status == 429:
        cls = RateLimitError
    elif status >= 500:
        cls = ServerError
    else:
        cls = APIError
    return cls(status, code, detail, response)
