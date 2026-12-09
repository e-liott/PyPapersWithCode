# Clients

Both clients expose the resource groups `papers`, `tasks`, `datasets` and `evaluations`
(see {doc}`resources`), and a `rate_limit` dict holding the quota state of the last response.

```{eval-rst}
.. currentmodule:: paperswithcode

.. autoclass:: PapersWithCode
   :members: leaderboard, health, close

.. autoclass:: AsyncPapersWithCode
   :members: leaderboard, health, aclose

.. autoclass:: ResponseCache
   :members:

.. autodata:: DEFAULT_BASE_URL
```
