# Contributing

```bash
uv venv && uv pip install -e ".[dev]"
uv run pytest -m "not live"   # offline tests
uv run pytest -m live         # tests against the real API (use sparingly)
uv run ruff check . && uv run ruff format .
uv run mypy src
```

Offline tests use `httpx.MockTransport`: add one for every new endpoint or fix.
Update `CHANGELOG.md` (the `Unreleased` section).

## Releasing a version

1. Bump `__version__` in `src/paperswithcode/__init__.py` and update `CHANGELOG.md`.
2. Commit, then tag: `git tag v0.2.0 && git push origin main --tags`.
3. The `Release` workflow tests, builds, publishes to PyPI and creates the GitHub release.
