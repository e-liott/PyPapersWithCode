# PyPapersWithCode

**A typed Python client, sync and async, for the public
[Papers with Code API](https://paperswithcode.co/docs/api).**

Search papers, read them as Markdown, browse tasks and datasets and pull leaderboards from
`https://paperswithcode.co/api/v1`, with Pydantic models instead of raw JSON.
The API is in beta, free, anonymous and read-only: **no API key needed**.

```python
from paperswithcode import PapersWithCode

with PapersWithCode() as pwc:
    for p in pwc.papers.search("attention is all you need", page_size=3):
        print(p.arxiv_id, p.title, p.published)
```

## Features

- **Typed models**: Pydantic models for papers, tasks, datasets, evaluations and leaderboards.
- **Sync and async**: {class}`~paperswithcode.PapersWithCode` and {class}`~paperswithcode.AsyncPapersWithCode`
  share the same interface.
- **Pagination handled**: iterators follow `next_page`, then `next_cursor` to go past the
  100-page limit.
- **Well-behaved**: retries with backoff and jitter on 429/5xx, honouring `Retry-After`.
- **Cached**: in-memory `max-age` cache with `ETag` / `If-None-Match` revalidation.
- **Clear errors**: typed exceptions mapped from the API's error `code`.
- **Leaderboards in one call**: `leaderboard()` resolves slugs and sorts by the metric's direction.

```{toctree}
:maxdepth: 2
:caption: User guide

installation
quickstart
endpoints
guide/pagination
guide/leaderboards
guide/async
errors
configuration
```

```{toctree}
:maxdepth: 2
:caption: Reference

api/clients
api/resources
api/models
api/errors
```

```{toctree}
:maxdepth: 1
:caption: Project

contributing
changelog
```

:::{note}
This is an independent project, not affiliated with Papers with Code or Hugging Face.
:::
