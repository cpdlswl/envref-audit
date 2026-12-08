# Changelog

## 0.6.0 (development)

- Generate blank configuration templates directly from static source references; no existing env file is required or read.
- Abort template output when supported files cannot be scanned.
- Use a dedicated import module (`envref_audit`) instead of installing a generic `audit` module, preserving the source script entry point.
- Build and smoke-test wheels outside the checkout and publish CI artifacts.
- Three additional regression tests; 23 total.

## 0.5.0

- Report duplicate example-file declarations with line numbers, without displaying values.
- Add opt-in `--fail-duplicates` for CI and tolerate UTF-8 BOM in the example file.
- Add two regression tests (20 total).
- Duplicate detection assumes one declaration per line; multiline values are a documented limitation.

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
