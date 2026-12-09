# Models

All responses are parsed into Pydantic v2 models. Unknown fields sent by the API are kept,
so new API fields do not break the client.

## Pages

```{eval-rst}
.. currentmodule:: paperswithcode

.. autopydantic_model:: Page

.. autopydantic_model:: PaperPage

.. autopydantic_model:: EvaluationPage
```

## Papers

```{eval-rst}
.. autopydantic_model:: PaperSummary

.. autopydantic_model:: Paper

.. autopydantic_model:: TrendingPaper

.. autopydantic_model:: PublicPaperMetadata

.. autopydantic_model:: PaperText
```

## Tasks and datasets

```{eval-rst}
.. autopydantic_model:: Task

.. autopydantic_model:: Dataset
```

## Leaderboards

```{eval-rst}
.. autopydantic_model:: LeaderboardMetric

.. autopydantic_model:: LeaderboardMetrics

.. autopydantic_model:: Evaluation
```

## Nested models

```{eval-rst}
.. automodule:: paperswithcode.models
   :members: AuthorLink, AppliedAuthorFilter, TaskSummary, MethodSummary, BenchmarkSummary,
             FrameworkSummary, OrganizationSummary, LeaderboardRankSummary, RelatedPaperSummary,
             Repository, ProjectPage, HfArtifactSummary, LinkedHfArtifacts, XThread,
             AbstractMentionPreview, AbstractMention, PaperFeedScope, TrendingRepository,
             TrendingScore, TrendingTask, PublicPaperLink, DatasetLeaderboardSummary,
             IntroducingPaper
   :no-index:
```
