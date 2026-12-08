# EnvRef Audit

A standalone Python CLI for checking static environment-variable references against a non-secret `.env.example` file. The aim is to help developers detect missing configuration before deployment.

This directory is an independent open-source utility, not course material. Initial release is experimental and has no claimed adoption or external contributor history.

## Usage

From this directory, run `python audit.py /path/to/project --json`. Python 3.10+ is required. Exit 1 indicates missing declarations; `--strict` also fails on skipped source files. The tool does not read real `.env` files by default or output their values.

## Contributions

Report reproducible issues and add regression tests for fixes. No credentials, generated engagement, or unrelated PRs. JavaScript and TypeScript detection is heuristic and can produce false positives. Dynamic references are outside the initial scope.

License: MIT.
