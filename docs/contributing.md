```{include} ../CONTRIBUTING.md
```

## Building the documentation

```bash
pip install -r docs/requirements.txt -e .
sphinx-build -W -b html docs docs/_build/html
```

The documentation is built on [Read the Docs](https://about.readthedocs.com/) from
`.readthedocs.yaml` on every push.
