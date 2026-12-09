# Leaderboards

{meth}`~paperswithcode.PapersWithCode.leaderboard` takes a dataset and a task (IDs or slugs),
picks the metric and sorts the evaluations by its direction:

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

## Step by step

The same thing with the underlying endpoints:

```python
ds = pwc.datasets.get("imagenet-1k")
task = pwc.datasets.tasks(ds.id)[0]
metrics = pwc.datasets.metrics(ds.id, task.id)
page = pwc.evaluations.list(dataset_id=ds.id, task_id=task.id, ordering="best_rank")
```

:::{note}
`metrics` holds values exactly as reported (often strings); `metric_values` holds the same
values as numbers (`None` when a value is not a plain number). Check the metric's direction,
the split and the evaluation setup before comparing results.
:::
