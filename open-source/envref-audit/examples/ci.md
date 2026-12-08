# Integrate EnvRef Audit into GitHub Actions

This tool is not currently published on PyPI. Install it from a reviewed immutable commit, not an unreviewed moving branch. Replace REVIEWED_COMMIT below with a full commit SHA from this repository. The example uses the current repository name; update the URL if it is renamed.

```yaml
name: Configuration contract
on: [push, pull_request]
permissions:
  contents: read
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install "git+https://github.com/cpdlswl/EE217.git@REVIEWED_COMMIT#subdirectory=open-source/envref-audit"
      - run: envref-audit . --strict --exclude generated
```

Commit only a non-secret `.env.example` containing the names of required configuration keys. Never commit your real credentials. Review findings before enforcing the check: the scanner is heuristic, not a secret scanner or full language parser. For an existing codebase with known missing declarations, use the documented JSON baseline mechanism.
