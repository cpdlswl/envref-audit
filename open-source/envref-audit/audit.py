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

def main():
    parser=argparse.ArgumentParser(description='Audit static environment references.')
    parser.add_argument('root', nargs='?',default='.')
    parser.add_argument('--example',default='.env.example')
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--strict',action='store_true')
    args=parser.parse_args()
    try:
        result=audit(args.root,args.example)
    except (ValueError,OSError,UnicodeError) as exc: parser.error(str(exc))
    if args.json: print(json.dumps(result,indent=2))
    else:
        for category in ('missing','unused','skipped'):
            print(f'{category}: '+(', '.join(result[category]) or 'none'))
    return int(bool(result['missing'] or (args.strict and result['skipped'])))

if __name__=='__main__': raise SystemExit(main())
