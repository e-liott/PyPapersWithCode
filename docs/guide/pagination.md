# Pagination

List endpoints come in two forms:

- `list()` returns **one page** ({class}`~paperswithcode.Page`), with its `results` and the
  information needed to fetch the next one;
- `iter()` returns an **iterator over items** that fetches pages as you go. Stop early with
  `max_items`.

```python
page = pwc.tasks.list(q="segmentation")
print(page.count, len(page.results))

for task in pwc.tasks.iter(q="segmentation", max_items=50):
    print(task.name)
```

## Past the 100-page limit

The API serves at most 100 pages with `page` numbers. Iterators then switch to `next_cursor`
when the API offers one, so they can walk the whole catalog.

```python
for p in pwc.papers.iter(author="Ashish Vaswani", order_by="date_published"):
    print(p.published, p.title)
```

With `order_by="date_published"` or `"citation_count"`, the iterator follows `next_cursor`.
Without filters, the default `trending` order only returns papers with a trending score from
the last 24 hours.

## Reading full text

{meth}`papers.read() <paperswithcode._resources.Papers.read>` returns one chunk of a paper's Markdown
text. {meth}`papers.read_all() <paperswithcode._resources.Papers.read_all>` fetches every chunk and
joins them:

```python
markdown = pwc.papers.read_all("1706.03762")
```
