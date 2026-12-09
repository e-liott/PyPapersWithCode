# Errors

Every error raised by the API is mapped to a typed exception, chosen from the HTTP status and
the error `code` in the response body.

```python
from paperswithcode import AmbiguousAuthorError

try:
    pwc.papers.list(author="Wei Wang")
except AmbiguousAuthorError as e:
    print(e.candidates)  # retry with author="<id>" or "@hf_username"
```

| Exception | Status | Example `code` values |
|---|---|---|
| {class}`~paperswithcode.BadRequestError` | 400 | `bad_request` |
| {class}`~paperswithcode.NotFoundError` | 404 | `not_found`, `paper_not_in_catalog` |
| {class}`~paperswithcode.AmbiguousAuthorError` / {class}`~paperswithcode.ConflictError` | 409 | `ambiguous_author` |
| {class}`~paperswithcode.ValidationError` | 422 | `validation_error`, `invalid_fields` (`.allowed`) |
| {class}`~paperswithcode.RateLimitError` | 429 (after retries) | `rate_limited` (`.retry_after`) |
| {class}`~paperswithcode.ServerError` | 5xx (after retries) | |

All of them inherit from {class}`~paperswithcode.APIError` (`status_code`, `code`, `detail`,
`response`), which itself derives from {class}`~paperswithcode.PwCError`. Catch `PwCError` to handle
any error raised by the library.
