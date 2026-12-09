# Resources

Each client exposes four resource groups: `pwc.papers`, `pwc.tasks`, `pwc.datasets` and
`pwc.evaluations`. With {class}`~paperswithcode.AsyncPapersWithCode`, the same methods return
awaitables, and `iter()` methods return async iterators.

```{eval-rst}
.. currentmodule:: paperswithcode._resources

.. autoclass:: Papers
   :members:

.. autoclass:: Tasks
   :members:

.. autoclass:: Datasets
   :members:

.. autoclass:: Evaluations
   :members:
```
