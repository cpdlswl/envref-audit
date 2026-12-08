"""Compatibility entry point for users of the original source script."""
from envref_audit import audit, compare_baseline, javascript_keys, main, python_keys

if __name__ == '__main__':
    raise SystemExit(main())
