# Changelog

All notable changes to this project are listed here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-09

### Added
- `PapersWithCode` (sync) and `AsyncPapersWithCode` (async) clients covering the 17 endpoints of API v1.
- Pydantic models for papers, tasks, datasets, evaluations and leaderboards.
- Automatic pagination (`next_page` and `next_cursor`).
- Retries with backoff on 429/5xx, honouring `Retry-After`.
- In-memory `max-age` cache with `ETag` revalidation.
- Typed exceptions mapped from the API's error `code`.
- `leaderboard()`, `papers.read_all()`, `papers.exists()` and `health()` helpers.

[Unreleased]: https://github.com/e-liott/PyPapersWithCode/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/e-liott/PyPapersWithCode/releases/tag/v0.1.0
