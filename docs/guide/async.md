# Async client

{class}`~paperswithcode.AsyncPapersWithCode` has the same methods as the sync client. Methods that
return a value are awaited; `iter()` methods return async iterators.

```python
import asyncio
from paperswithcode import AsyncPapersWithCode


async def main():
    async with AsyncPapersWithCode() as pwc:
        page = await pwc.papers.search("diffusion")
        async for task in pwc.tasks.iter(q="segmentation", max_items=20):
            print(task.name)


asyncio.run(main())
```

Without `async with`, call `await pwc.aclose()` when you are done.

:::{tip}
Send requests one at a time, even with the async client: the API asks clients not to
parallelise them.
:::
