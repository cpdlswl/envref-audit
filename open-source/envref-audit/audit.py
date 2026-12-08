import argparse
import ast
import json
import os
import re
from pathlib import Path

KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
DECL = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
JS = re.compile(r'''\b(?:process\.env|import\.meta\.env)(?:\.([A-Za-z_][A-Za-z0-9_]*)|\[\s*['"]([A-Za-z_][A-Za-z0-9_]*)['"]\s*\])''')
SKIP = {'.git','node_modules','.venv','venv','dist','build','__pycache__','.next','coverage'}

def python_keys(source):
    tree = ast.parse(source)
    found = set()
    def dotted(node):
        if isinstance(node, ast.Name): return node.id
        if isinstance(node, ast.Attribute): return dotted(node.value) + '.' + node.attr
        return ''
    for node in ast.walk(tree):
        val = None
        if isinstance(node, ast.Call) and dotted(node.func) in {'os.getenv','os.environ.get','getenv','environ.get'} and node.args:
            val = node.args[0]
        elif isinstance(node, ast.Subscript) and dotted(node.value) in {'os.environ','environ'}:
            val = node.slice
        if isinstance(val, ast.Constant) and isinstance(val.value,str) and KEY.fullmatch(val.value):
            found.add(val.value)
    return found

def audit(root, example='.env.example'):
    root = Path(root).resolve()
    contract = (root / example).resolve()
    if not root.is_dir() or not contract.is_relative_to(root) or not contract.is_file():
        raise ValueError('Root and example file must exist; example must be inside root')
    declared = {m.group(1) for line in contract.read_text(encoding='utf-8').splitlines() if (m:=DECL.match(line))}
    used = {}; skipped = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not (Path(folder)/d).is_symlink())
        for filename in sorted(files):
            path = Path(folder)/filename
            rel = path.relative_to(root)
            if path.is_symlink() or not path.is_file(): continue
            if path.suffix not in {'.py','.js','.jsx','.ts','.tsx','.mjs','.cjs'}: continue
            try:
                if path.stat().st_size > 1_000_000: raise ValueError('file too large')
                source = path.read_text(encoding='utf-8')
                keys = python_keys(source) if path.suffix=='.py' else {a or b for a,b in JS.findall(source)}
            except (OSError, UnicodeError, SyntaxError, ValueError):
                skipped.append(rel.as_posix()); continue
            for key in keys: used.setdefault(key,[]).append(rel.as_posix())
    return {'missing': sorted(set(used)-declared), 'unused': sorted(declared-set(used)), 'references': dict(sorted(used.items())), 'skipped': skipped}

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
    args=parser.parse_args()
    try:
        result=audit(args.root,args.example)
        if args.baseline:
            result.update(compare_baseline(result,json.loads(args.baseline.read_text(encoding='utf-8'))))
    except (ValueError,OSError,UnicodeError) as exc: parser.error(str(exc))
    if args.json: print(json.dumps(result,indent=2))
    else:
        for category in ('missing','unused','skipped') + (('new_missing','resolved_missing') if args.baseline else ()):
            print(f'{category}: '+(', '.join(result[category]) or 'none'))
        if args.baseline:
            for key, paths in result['new_missing_references'].items():
                print(f'new reference {key}: '+', '.join(paths))
    violations = (result['new_missing'] or result['new_missing_references']) if args.baseline else result['missing']
    return int(bool(violations or (args.strict and result['skipped'])))

if __name__=='__main__': raise SystemExit(main())
