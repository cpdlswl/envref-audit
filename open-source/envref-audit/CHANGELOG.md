# Changelog

## 0.4.0

- Token-based static JavaScript property recognition, including whitespace, comments and optional chaining after `env`.
- Ignore ordinary comments, quoted strings and plain template literals.
- Add five regression tests (18 total).
- Document installation and CI usage. Full JavaScript parsing remains out of scope.

## 0.3.0

- Resolve simple Python `os` import aliases, including keyword `key` arguments.
- Ignore ambiguous names and write-only `os.environ` subscripts.
- Add repeatable root-relative path exclusions.
- Add five regression tests (13 total).

Known limitations: JavaScript/TypeScript matching remains heuristic; Python alias handling is intentionally conservative.

## 0.2.0

- Reviewed JSON baselines for incremental adoption.
- Installable CLI, CI matrix and contribution guidelines.
