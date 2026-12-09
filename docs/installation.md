# Installation

```bash
pip install "git+https://github.com/e-liott/PyPapersWithCode"
```

Requires Python ≥ 3.10. The only dependencies are [`httpx`](https://www.python-httpx.org/)
and [`pydantic`](https://docs.pydantic.dev/) v2.

The package is imported as `paperswithcode`:

```python
import paperswithcode

print(paperswithcode.__version__)
```

## From source

```bash
git clone https://github.com/e-liott/PyPapersWithCode && cd PyPapersWithCode
pip install -e ".[dev]"
```
