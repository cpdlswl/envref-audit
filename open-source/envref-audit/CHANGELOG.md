# Changelog

## 0.3.0

- Resolve simple Python `os` import aliases, including keyword `key` arguments.
- Ignore ambiguous names and write-only `os.environ` subscripts.
- Add repeatable root-relative path exclusions.
- Add five regression tests (13 total).

Known limitations: JavaScript/TypeScript matching remains heuristic; Python alias handling is intentionally conservative.

## 0.2.0

- Reviewed JSON baselines for incremental adoption.
- Installable CLI, CI matrix and contribution guidelines.
