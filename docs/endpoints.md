# Endpoints

Every endpoint of API v1 is covered. Methods are grouped by resource on the client:
`pwc.papers`, `pwc.tasks`, `pwc.datasets` and `pwc.evaluations`.

| Method | Endpoint | Returns |
|---|---|---|
| `papers.list(**filters)` | `GET /papers/` | {class}`~paperswithcode.PaperPage` |
| `papers.iter(max_items=…, **filters)` | same, every page | iterator of {class}`~paperswithcode.Paper` |
| `papers.search(q, …)` / `papers.iter_search(q, …)` | `GET /papers/search` | `Page[PaperSummary]` |
| `papers.recent(limit)` | `GET /papers/recent` | `list[PaperSummary]` |
| `papers.trending(limit, max_age_days=, min_velocity=)` | `GET /papers/trending` | `list[TrendingPaper]` |
| `papers.get(id, include_resources=)` | `GET /papers/{id}` | {class}`~paperswithcode.Paper` |
| `papers.get_arxiv(arxiv_id, version=)` | `GET /papers/arxiv/{id}` | {class}`~paperswithcode.Paper` |
| `papers.exists(id)` | `HEAD /papers/{id}` | `bool` |
| `papers.public_metadata(identifier)` | `GET /papers/{id}/public-metadata` | {class}`~paperswithcode.PublicPaperMetadata` |
| `papers.find_by_title(title)` | `GET /papers/public-metadata/search` | {class}`~paperswithcode.PublicPaperMetadata` |
| `papers.read(id, offset=, limit=, content_version=)` | `GET /research/papers/{id}/read` | {class}`~paperswithcode.PaperText` (one chunk) |
| `papers.read_all(id)` | same, every chunk | `str` |
| `tasks.list(…)` / `tasks.iter(…)` / `tasks.get(id_or_slug)` | `/tasks/` | `Page[Task]` / {class}`~paperswithcode.Task` |
| `datasets.list(…)` / `datasets.iter(…)` / `datasets.get(id_or_slug, task=, include_paper=)` | `/datasets/` | `Page[Dataset]` / {class}`~paperswithcode.Dataset` |
| `datasets.tasks(dataset)` | `GET /datasets/{id}/tasks/` | `Page[Task]` |
| `datasets.metrics(dataset, task)` | `GET /datasets/{id}/tasks/{id}/metrics` | {class}`~paperswithcode.LeaderboardMetrics` |
| `evaluations.list(…)` / `evaluations.iter(…)` / `evaluations.get(id)` | `/evaluations/` | {class}`~paperswithcode.EvaluationPage` / {class}`~paperswithcode.Evaluation` |
| `leaderboard(dataset, task, metric=, max_items=)` | combines the above | `list[Evaluation]` |
| `health()` | `GET /health` | `dict` |

The full signatures are in {doc}`api/resources`.
