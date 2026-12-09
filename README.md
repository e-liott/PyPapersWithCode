<div align="center">

# PyPapersWithCode

**A typed Python client, sync and async, for the public [Papers with Code API](https://paperswithcode.co/docs/api).**

[![CI](https://github.com/e-liott/PyPapersWithCode/actions/workflows/ci.yml/badge.svg)](https://github.com/e-liott/PyPapersWithCode/actions/workflows/ci.yml)
[![Documentation](https://readthedocs.org/projects/pypaperswithcode/badge/?version=latest)](https://pypaperswithcode.readthedocs.io/)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](https://github.com/e-liott/PyPapersWithCode/blob/main/pyproject.toml)
[![Typed](https://img.shields.io/badge/typing-mypy-2a6db2)](https://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/e-liott/PyPapersWithCode/blob/main/LICENSE)

[Documentation](https://pypaperswithcode.readthedocs.io/) · [Installation](#installation) · [Quick start](#quick-start) · [Endpoints](#endpoints) · [Examples](#examples) · [Errors](#errors) · [Rate limits](#rate-limits-and-caching)

</div>

---

Search papers, read them as Markdown, browse tasks and datasets and pull leaderboards from
`https://paperswithcode.co/api/v1`, with Pydantic models instead of raw JSON.
The API is in beta, free, anonymous and read-only: **no API key needed**.

## Features

- **Typed models** – Pydantic models for papers, tasks, datasets, evaluations and leaderboards.
- **Sync and async** – `PapersWithCode` and `AsyncPapersWithCode` share the same interface.
- **Pagination handled** – iterators follow `next_page`, then `next_cursor` to go past the 100-page limit.
- **Well-behaved** – retries with backoff and jitter on 429/5xx, honouring `Retry-After`.
- **Cached** – in-memory `max-age` cache with `ETag` / `If-None-Match` revalidation.
- **Clear errors** – typed exceptions mapped from the API's error `code`.
- **Leaderboards in one call** – `leaderboard()` resolves slugs and sorts by the metric's direction.

## Installation

```bash
pip install "git+https://github.com/e-liott/PyPapersWithCode"
```

Requires Python ≥ 3.10. Dependencies: [`httpx`](https://www.python-httpx.org/) and
[`pydantic`](https://docs.pydantic.dev/) v2.

## Quick start

```python
from paperswithcode import PapersWithCode

with PapersWithCode() as pwc:
    # Search titles, abstracts and arXiv IDs
    for p in pwc.papers.search("attention is all you need", page_size=3):
        print(p.arxiv_id, p.title, p.published)

    # Paper detail (arXiv ID or catalog ID), with its code repositories
    paper = pwc.papers.get("1706.03762", include_resources=True)
    print(paper.citation_count, [r.url for r in paper.repositories])

    # Full text as Markdown
    markdown = pwc.papers.read_all("1706.03762")
```

```text
1706.03762 Attention Is All You Need 2017-06-12
2304.04556 Attention: Marginal Probability is All You Need? 2023-04-07
2601.15380 You Need Better Attention Priors 2026-01-21
```

## Endpoints

<details open>
<summary>Every endpoint of API v1 is covered.</summary>

| Method | Endpoint | Returns |
|---|---|---|
| `papers.list(**filters)` | `GET /papers/` | `PaperPage` |
| `papers.iter(max_items=…, **filters)` | same, every page | iterator of `Paper` |
| `papers.search(q, …)` / `papers.iter_search(q, …)` | `GET /papers/search` | `Page[PaperSummary]` |
| `papers.recent(limit)` | `GET /papers/recent` | `list[PaperSummary]` |
| `papers.trending(limit, max_age_days=, min_velocity=)` | `GET /papers/trending` | `list[TrendingPaper]` |
| `papers.get(id, include_resources=)` | `GET /papers/{id}` | `Paper` |
| `papers.get_arxiv(arxiv_id, version=)` | `GET /papers/arxiv/{id}` | `Paper` |
| `papers.exists(id)` | `HEAD /papers/{id}` | `bool` |
| `papers.public_metadata(identifier)` | `GET /papers/{id}/public-metadata` | `PublicPaperMetadata` |
| `papers.find_by_title(title)` | `GET /papers/public-metadata/search` | `PublicPaperMetadata` |
| `papers.read(id, offset=, limit=, content_version=)` | `GET /research/papers/{id}/read` | `PaperText` (one chunk) |
| `papers.read_all(id)` | same, every chunk | `str` |
| `tasks.list(…)` / `tasks.iter(…)` / `tasks.get(id_or_slug)` | `/tasks/` | `Page[Task]` / `Task` |
| `datasets.list(…)` / `datasets.iter(…)` / `datasets.get(id_or_slug, task=, include_paper=)` | `/datasets/` | `Page[Dataset]` / `Dataset` |
| `datasets.tasks(dataset)` | `GET /datasets/{id}/tasks/` | `Page[Task]` |
| `datasets.metrics(dataset, task)` | `GET /datasets/{id}/tasks/{id}/metrics` | `LeaderboardMetrics` |
| `evaluations.list(…)` / `evaluations.iter(…)` / `evaluations.get(id)` | `/evaluations/` | `EvaluationPage` / `Evaluation` |
| `leaderboard(dataset, task, metric=, max_items=)` | combines the above | `list[Evaluation]` |
| `health()` | `GET /health` | `dict` |

</details>

Parameters keep the API's names. Booleans, dates (`datetime.date`), lists (`author=[…]` is
repeated) and `fields=["id", "title"]` are encoded for you.

## Examples

### Reading a leaderboard

```python
rows = pwc.leaderboard("imagenet-1k", "image-classification", metric="Accuracy", max_items=3)
for e in rows:
    print(e.best_rank, e.model_name, e.metric_values["Accuracy"])
```

```text
1 SATA-B* 94.9
2 CeiT-S (PGD-AT + Ours) 92.4
3 CoCa (finetuned) 91.0
```

The same thing step by step:

```python
ds = pwc.datasets.get("imagenet-1k")
task = pwc.datasets.tasks(ds.id)[0]
metrics = pwc.datasets.metrics(ds.id, task.id)
page = pwc.evaluations.list(dataset_id=ds.id, task_id=task.id, ordering="best_rank")
```

> **Note**
> `metrics` holds values exactly as reported (often strings); `metric_values` holds the same
> values as numbers (`None` when a value is not a plain number). Check the metric's direction,
> the split and the evaluation setup before comparing results.

### Every paper by an author, past 100 pages

```python
for p in pwc.papers.iter(author="Ashish Vaswani", order_by="date_published"):
    print(p.published, p.title)
```

With `order_by="date_published"` or `"citation_count"`, the iterator follows `next_cursor`
and can walk the whole catalog. Without filters, the default `trending` order only returns
papers with a trending score from the last 24 hours.

### Smaller responses

```python
page = pwc.papers.list(order_by="citation_count", fields=["id", "title", "citation_count"])
```

### Async client

```python
import asyncio
from paperswithcode import AsyncPapersWithCode


async def main():
    async with AsyncPapersWithCode() as pwc:
        page = await pwc.papers.search("diffusion")
        async for task in pwc.tasks.iter(q="segmentation", max_items=20):
            print(task.name)


asyncio.run(main())
```

## Errors

```python
from paperswithcode import AmbiguousAuthorError

try:
    pwc.papers.list(author="Wei Wang")
except AmbiguousAuthorError as e:
    print(e.candidates)  # retry with author="<id>" or "@hf_username"
```

| Exception | Status | Example `code` values |
|---|---|---|
| `BadRequestError` | 400 | `bad_request` |
| `NotFoundError` | 404 | `not_found`, `paper_not_in_catalog` |
| `AmbiguousAuthorError` / `ConflictError` | 409 | `ambiguous_author` |
| `ValidationError` | 422 | `validation_error`, `invalid_fields` (`.allowed`) |
| `RateLimitError` | 429 (after retries) | `rate_limited` (`.retry_after`) |
| `ServerError` | 5xx (after retries) | |

All of them inherit from `APIError` (`status_code`, `code`, `detail`, `response`), which
itself derives from `PwCError`.

## Rate limits and caching

The API allows about 120 requests/min per IP (60/min for list and search endpoints).
The client:

- retries up to `max_retries=3` times on 429/5xx and network errors, waiting at least
  `Retry-After`;
- keeps responses in memory (`cache=True`) for their `max-age` (60 s), then revalidates
  them with their `ETag`;
- exposes the quota state after each request in `pwc.rate_limit`, for example
  `{"catalog": {"r": 58, "t": 2}}`.

> **Tip**
> Send requests one at a time: the API asks clients not to parallelise them.

Everything is configurable:

```python
PapersWithCode(timeout=30, max_retries=5, backoff=2.0, cache=False, user_agent="my-project/1.0")
```

## Development

```bash
git clone https://github.com/e-liott/PyPapersWithCode && cd PyPapersWithCode
pip install -e ".[dev]"
pytest -m "not live"   # offline tests (httpx.MockTransport)
pytest -m live         # against the real API
```

Contributions are welcome: see [CONTRIBUTING.md](https://github.com/e-liott/PyPapersWithCode/blob/main/CONTRIBUTING.md).

## License

[MIT](https://github.com/e-liott/PyPapersWithCode/blob/main/LICENSE).
This is an independent project, not affiliated with Papers with Code or Hugging Face.
