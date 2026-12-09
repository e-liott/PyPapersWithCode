# Quick start

Open a client with a `with` block so its HTTP connection is closed at the end:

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

Without a `with` block, call {meth}`~paperswithcode.PapersWithCode.close` when you are done.

## Parameters

Parameters keep the API's names. Values are encoded for you:

- booleans become `true` / `false`;
- {class}`datetime.date` values become `YYYY-MM-DD`;
- lists are repeated (`author=["a", "b"]` sends `author=a&author=b`);
- `fields=["id", "title"]` is comma-joined;
- `None` values are dropped.

To get smaller responses, ask only for the fields you need:

```python
page = pwc.papers.list(order_by="citation_count", fields=["id", "title", "citation_count"])
```

## Next steps

- {doc}`endpoints` lists every method and the endpoint it calls.
- {doc}`guide/pagination` explains `list()` versus `iter()`.
- {doc}`guide/leaderboards` shows how to pull benchmark results.
