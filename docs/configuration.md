# Configuration, rate limits and caching

Both clients take the same keyword arguments:

```python
PapersWithCode(timeout=30, max_retries=5, backoff=2.0, cache=False, user_agent="my-project/1.0")
```

| Argument | Default | Meaning |
|---|---|---|
| `base_url` | `https://paperswithcode.co/api/v1` | API root. |
| `timeout` | `30` | Request timeout in seconds. |
| `max_retries` | `3` | Retries on 429 / 5xx and network errors. |
| `backoff` | `1.0` | Base delay in seconds for exponential backoff (with jitter). |
| `cache` | `True` | In-memory cache; pass `False` to disable it, or your own {class}`~paperswithcode.ResponseCache`. |
| `user_agent` | `PyPapersWithCode/<version>` | Custom `User-Agent` header. |
| `http_client` | `None` | Your own `httpx.Client` / `httpx.AsyncClient` (proxies, transports…). |

## Rate limits

The API allows about 120 requests/min per IP (60/min for list and search endpoints).
The client:

- retries up to `max_retries` times on 429/5xx and network errors, waiting at least
  `Retry-After`;
- exposes the quota state after each request in `pwc.rate_limit`, for example
  `{"catalog": {"r": 58, "t": 2}}`.

:::{tip}
Send requests one at a time: the API asks clients not to parallelise them.
:::

## Caching

With `cache=True`, responses are kept in memory for their `max-age` (60 s), then revalidated
with their `ETag` (`If-None-Match`). A `304 Not Modified` reuses the cached body.
