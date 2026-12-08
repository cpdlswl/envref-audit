import argparse
import ast
import json
from fnmatch import fnmatchcase
import os
import re
import sys
from pathlib import Path

KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
DECL = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")

SKIP = {'.git','node_modules','.venv','venv','dist','build','__pycache__','.next','coverage'}

# Lightweight lexical scanner, not a complete JavaScript parser.
JS_TOKEN = re.compile(r"""(?P<space>\s+)|(?P<comment>//[^\r\n]*|/\*[\s\S]*?(?:\*/|\Z))|(?P<string>"(?:\\[\s\S]|[^"\\])*"|\'(?:\\[\s\S]|[^\'\\])*\')|(?P<template>`(?:\\[\s\S]|[^`\\])*`)|(?P<ident>[$A-Za-z_][$A-Za-z_0-9]*)|(?P<punct>\?\.|.)""", re.DOTALL)

def javascript_keys(source):
    """Recognize static property accesses outside ordinary comments and strings."""
    tokens = [(m.lastgroup, m.group()) for m in JS_TOKEN.finditer(source)
              if m.lastgroup not in {'space', 'comment'}]
    found = set()
    for i, (kind, value) in enumerate(tokens):
        if kind != 'ident' or value not in {'process', 'import'}:
            continue
        if i and tokens[i-1][1] in {'.', '?.'}:
            continue
        prefix = ['process', '.', 'env'] if value == 'process' else ['import', '.', 'meta', '.', 'env']
        if [v for _, v in tokens[i:i+len(prefix)]] != prefix:
            continue
        j = i + len(prefix)
        if j + 1 >= len(tokens):
            continue
        op = tokens[j][1]
        if op in {'.', '?.'} and tokens[j+1][0] == 'ident':
            key = tokens[j+1][1]
        else:
            if op == '?.':
                j += 1
            if j + 2 >= len(tokens) or tokens[j][1] != '[' or tokens[j+1][0] != 'string' or tokens[j+2][1] != ']':
                continue
            key = tokens[j+1][1][1:-1]
        if KEY.fullmatch(key):
            found.add(key)
    return found

def python_keys(source):
    """Resolve simple os imports and aliases; do not assume bare names are os."""
    tree = ast.parse(source)
    found = set()
    aliases = {}
    ambiguous = set()

    def bind(name, target):
        if name in aliases and aliases[name] != target:
            ambiguous.add(name)
        aliases[name] = target

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.name == 'os':
                    bind(item.asname or 'os', 'os')
                else:
                    ambiguous.add(item.asname or item.name.split('.')[0])
        elif isinstance(node, ast.ImportFrom):
            for item in node.names:
                if node.module == 'os' and node.level == 0 and item.name in {'getenv','environ'}:
                    bind(item.asname or item.name, 'os.' + item.name)
                else:
                    ambiguous.add(item.asname or item.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            ambiguous.add(node.id)
        elif isinstance(node, ast.arg):
            ambiguous.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ambiguous.add(node.name)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            ambiguous.add(node.name)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            ambiguous.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            ambiguous.add(node.rest)

    def dotted(node):
        if isinstance(node, ast.Name):
            return aliases.get(node.id, '') if node.id not in ambiguous else ''
        if isinstance(node, ast.Attribute):
            base = dotted(node.value)
            return base + '.' + node.attr if base else ''
        return ''

    for node in ast.walk(tree):
        val = None
        if isinstance(node, ast.Call) and dotted(node.func) in {'os.getenv','os.environ.get'}:
            if node.args:
                val = node.args[0]
            else:
                val = next((kw.value for kw in node.keywords if kw.arg == 'key'), None)
        elif isinstance(node, ast.Subscript) and dotted(node.value) == 'os.environ':
            if isinstance(node.ctx, ast.Load):
                val = node.slice
        if isinstance(val, ast.Constant) and isinstance(val.value,str) and KEY.fullmatch(val.value):
            found.add(val.value)
    return found


def scan_references(root, exclude=()):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Project root must be a directory')
    def excluded(path):
        return any(fnmatchcase(path, pattern) for pattern in exclude)
    used = {}; skipped = []
    def walk_error(error):
        path = Path(error.filename) if error.filename else root
        try:
            skipped.append(path.relative_to(root).as_posix())
        except ValueError:
            skipped.append('.')
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not (Path(folder)/d).is_symlink() and not excluded((Path(folder)/d).relative_to(root).as_posix()))
        for filename in sorted(files):
            path = Path(folder)/filename
            rel = path.relative_to(root)
            if path.is_symlink() or not path.is_file() or excluded(rel.as_posix()): continue
            if path.suffix not in {'.py','.js','.jsx','.ts','.tsx','.mjs','.cjs'}: continue
            try:
                if path.stat().st_size > 1_000_000: raise ValueError('file too large')
                source = path.read_text(encoding='utf-8')
                keys = python_keys(source) if path.suffix=='.py' else javascript_keys(source)
            except (OSError, UnicodeError, SyntaxError, ValueError):
                skipped.append(rel.as_posix()); continue
            for key in keys: used.setdefault(key,[]).append(rel.as_posix())
    return dict(sorted(used.items())), sorted(set(skipped))


def audit(root, example='.env.example', exclude=()):
    root = Path(root).resolve()
    contract = (root / example).resolve()
    if not root.is_dir() or not contract.is_relative_to(root) or not contract.is_file():
        raise ValueError('Root and example file must exist; example must be inside root')
    declarations = {}
    for number, line in enumerate(contract.read_text(encoding='utf-8-sig').splitlines(), 1):
        if match := DECL.match(line):
            declarations.setdefault(match.group(1), []).append(number)
    declared = set(declarations)
    duplicates = {key: lines for key, lines in sorted(declarations.items()) if len(lines) > 1}
    used, skipped = scan_references(root, exclude)
    return {'missing': sorted(set(used)-declared), 'unused': sorted(declared-set(used)), 'references': dict(sorted(used.items())), 'skipped': skipped, 'duplicates': duplicates}

def compare_baseline(result, baseline):
    """Report new missing keys and new file-level missing references."""
    if not isinstance(baseline, dict) or not isinstance(baseline.get('missing'), list) or not isinstance(baseline.get('references'), dict):
        raise ValueError('Invalid baseline report')
    if not all(isinstance(k, str) for k in baseline['missing']):
        raise ValueError('Invalid baseline missing list')
    if not all(isinstance(k, str) and isinstance(v, list) and all(isinstance(p, str) for p in v) for k,v in baseline['references'].items()):
        raise ValueError('Invalid baseline references')
    old = set(baseline['missing'])
    current = set(result['missing'])
    return {'new_missing': sorted(current-old), 'resolved_missing': sorted(old-current),
            'new_missing_references': {k: sorted(set(result['references'][k])-set(baseline['references'].get(k,[]) if k in old else [])) for k in sorted(current) if set(result['references'][k])-set(baseline['references'].get(k,[]) if k in old else [])}}

def main():
    parser=argparse.ArgumentParser(description='Audit static environment references.')
    parser.add_argument('root', nargs='?',default='.')
    parser.add_argument('--example',default='.env.example')
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--strict',action='store_true')
    parser.add_argument('--baseline', type=Path, help='Compare against a reviewed JSON report.')
    parser.add_argument('--exclude', action='append', default=[], metavar='GLOB', help='Exclude matching root-relative paths; repeatable.')
    parser.add_argument('--fail-duplicates', action='store_true', help='Fail on repeated declarations in the example contract.')
    parser.add_argument('--template', action='store_true', help='Print blank declarations from source references; never read an env file.')
    args=parser.parse_args()
    if args.template and (args.json or args.baseline or args.fail_duplicates or args.example != '.env.example'):
        parser.error('--template cannot be combined with report or contract options')
    try:
        if args.template:
            used, skipped = scan_references(args.root, args.exclude)
            if skipped:
                print('Template generation stopped: could not scan '+', '.join(skipped), file=sys.stderr)
                return 1
            for key in used:
                print(f'{key}=')
            return 0
        result=audit(args.root,args.example,args.exclude)
        if args.baseline:
            result.update(compare_baseline(result,json.loads(args.baseline.read_text(encoding='utf-8'))))
    except (ValueError,OSError,UnicodeError) as exc: parser.error(str(exc))
    if args.json: print(json.dumps(result,indent=2))
    else:
        for category in ('missing','unused','skipped') + (('new_missing','resolved_missing') if args.baseline else ()):
            print(f'{category}: '+(', '.join(result[category]) or 'none'))
        for key, lines in result['duplicates'].items():
            print(f'duplicate {key}: lines '+', '.join(map(str, lines)))
        if args.baseline:
            for key, paths in result['new_missing_references'].items():
                print(f'new reference {key}: '+', '.join(paths))
    violations = (result['new_missing'] or result['new_missing_references']) if args.baseline else result['missing']
    return int(bool(violations or (args.strict and result['skipped']) or (args.fail_duplicates and result['duplicates'])))

if __name__=='__main__': raise SystemExit(main())
