# EnvRef Audit

Dependency-free static environment-variable contract checking for Python and JavaScript/TypeScript projects. Detect missing example declarations before deployment, including new file-level references in legacy projects.

## Install locally

From this directory, run `python -m pip install .` to install the `envref-audit` command. This project is not yet published on PyPI.

## Run

Python 3.10 or later. From this directory:

```sh
python audit.py /path/to/project --json
python audit.py /path/to/project --strict
python -m unittest -v
```

The scanner does not read real .env files by default, does not print variable values, and makes no network requests. Only pass a non-secret example contract. Exit 1 means missing declarations (or skipped source files in strict mode); exit 2 means invalid input.

## Generate a blank configuration template

For a new project, run `envref-audit /path/to/project --template` to print sorted, unique variable declarations with blank values. This mode does not require or read an existing .env file, does not copy source-code defaults, and does not modify any files.

Review the output before saving it as a new .env.example. Do not redirect it over an existing contract. Template generation fails without emitting partial declarations if a supported source file cannot be scanned. Static analysis remains heuristic; dynamic keys and unsupported syntax may be missed.

## Exclude generated sources

Repeat `--exclude` with root-relative paths or glob patterns. Quote patterns to avoid shell expansion.

```sh
python audit.py . --exclude generated --exclude 'fixtures/*' --strict
```

## Gradual adoption

Capture a baseline at a reviewed commit, then check new work against it.

```sh
python audit.py /path/to/project --json > baseline.json
python audit.py /path/to/project --baseline baseline.json --strict
```

The initial command may exit 1 if declarations are missing. Review the baseline before committing it; it includes variable names and source paths. The next command fails on new missing keys or new source files referencing previously missing keys. Existing debt remains visible.

## Limitations

Python references are detected using AST. JavaScript/TypeScript detection uses a lightweight lexical scanner: it skips ordinary comments, quoted strings and plain template literals, and recognizes static dot and bracket property accesses. It is not a full parser: regex literals, template interpolations (especially nested templates), shadowed identifiers, JSX text and escaped property keys are not reliably handled. Simple Python `import os as ...` and `from os import ... as ...` aliases are supported. Names rebound anywhere in a file are conservatively ignored, so some valid references may be missed. Dynamic keys are not supported. This tool is not a secret scanner. Unused declarations are informational.

## Duplicate declarations

The JSON report includes a `duplicates` mapping from repeated key names to declaration line numbers. The text output also lists these findings. To fail CI on duplicates, add `--fail-duplicates`. Values are never included. Detection is line-based and assumes one declaration per line; multiline quoted values may cause false positives.

## Continuous integration

See [CI integration example](examples/ci.md) for a copyable GitHub Actions job. It installs from a reviewed Git commit and checks a non-secret contract.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed. Initial public prototype; no adoption or external contributor claims.
