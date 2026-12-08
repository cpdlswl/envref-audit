import tempfile
import unittest
from pathlib import Path
from envref_audit import audit, python_keys, compare_baseline, javascript_keys, scan_references
import subprocess
import sys
import json

class AuditTest(unittest.TestCase):
    def test_python(self):
        self.assertEqual(python_keys('import os\nx=os.getenv("A")\ny=os.environ["B"]\nz=os.environ.get("C")\n# os.getenv("NO")'), {'A','B','C'})
    def test_missing_unused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'.env.example').write_text('A=placeholder\nUNUSED=\n'); (p/'.env').write_text('SECRET=private')
            (p/'app.py').write_text('import os\nos.getenv("A")\nos.getenv("B")')
            (p/'app.ts').write_text('process.env["C"]; import.meta.env.VITE_X;')
            (p/'node_modules').mkdir(); (p/'node_modules'/'x.js').write_text('process.env.NO')
            r=audit(p); self.assertEqual(r['missing'],['B','C','VITE_X']); self.assertEqual(r['unused'],['UNUSED']); self.assertNotIn('SECRET',str(r)); self.assertNotIn('NO',r['references'])
    def test_invalid_python(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'.env.example').touch(); (p/'bad.py').write_text('def !')
            self.assertEqual(audit(p)['skipped'],['bad.py'])
    def test_external_contract(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'app').mkdir(); (p/'other').touch()
            with self.assertRaises(ValueError): audit(p/'app','../other')
    def test_baseline(self):
        old={'missing':['A','C'],'references':{'A':['x.py'],'C':['z.py']}}
        new={'missing':['A','B'],'references':{'A':['x.py','y.py'],'B':['a.js']}}
        self.assertEqual(compare_baseline(new,old),{'new_missing':['B'],'resolved_missing':['C'],'new_missing_references':{'A':['y.py'],'B':['a.js']}})
    def test_invalid_baseline(self):
        with self.assertRaises(ValueError): compare_baseline({}, {'missing': ['A'], 'references': {'A': 'x.py'}})
    def test_cli_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'.env.example').touch(); (p/'app.py').write_text('import os\nos.getenv("A")')
            cmd=[sys.executable,str(Path(__file__).with_name('audit.py')),d,'--json']
            first=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(first.returncode,1)
            baseline=p/'baseline.json';baseline.write_text(first.stdout)
            same=subprocess.run(cmd+['--baseline',str(baseline)],capture_output=True,text=True)
            self.assertEqual(same.returncode,0)
            (p/'new.py').write_text('import os\nos.getenv("A")')
            new=subprocess.run(cmd+['--baseline',str(baseline)],capture_output=True,text=True)
            self.assertEqual(new.returncode,1);self.assertEqual(json.loads(new.stdout)['new_missing_references'],{'A':['new.py']})
    def test_symlink_skip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'app').mkdir();(p/'external').mkdir();(p/'app'/'.env.example').touch();(p/'external'/'x.py').write_text('import os\nos.getenv("OUTSIDE")')
            try: (p/'app'/'linked').symlink_to(p/'external',target_is_directory=True)
            except OSError: self.skipTest('symlinks unavailable')
            self.assertEqual(audit(p/'app')['missing'],[])
    def test_python_aliases(self):
        src = 'import os as operating\nfrom os import getenv as get, environ as env\noperating.getenv("A")\nget(key="B")\nenv["C"]\nenv.get("D")'
        self.assertEqual(python_keys(src), {'A','B','C','D'})
    def test_unrelated_functions(self):
        src = 'from other import getenv\ngetenv("WRONG")\nclass X: pass\nos=X()\nos.getenv("WRONG2")'
        self.assertEqual(python_keys(src), set())
    def test_shadowed_alias(self):
        src = 'import os as env\ndef f(env):\n    return env.getenv("WRONG")'
        self.assertEqual(python_keys(src), set())
    def test_python_write_only(self):
        self.assertEqual(python_keys('import os\nos.environ["WRITTEN"]="x"\nx=os.environ["READ"]'), {'READ'})
    def test_exclude(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'.env.example').touch();(p/'generated').mkdir()
            (p/'generated'/'x.py').write_text('import os\nos.getenv("NO")')
            (p/'fixture.py').write_text('import os\nos.getenv("NO2")')
            (p/'app.py').write_text('import os\nos.getenv("YES")')
            self.assertEqual(audit(p, exclude=['generated','fixture.py'])['missing'],['YES'])
    def test_js_comments_strings(self):
        src = """// process.env.COMMENT
/* process.env.BLOCK */
const text = "process.env.STRING";
const other = 'import.meta.env.FAKE';
const value = process.env.ACTUAL;
"""
        self.assertEqual(javascript_keys(src), {'ACTUAL'})
    def test_js_brackets_and_whitespace(self):
        src = """process /* note */ . env [ "ONE" ];
import . meta . env . TWO;
process.env?.THREE;
process.env?.['FOUR'];"""
        self.assertEqual(javascript_keys(src), {'ONE','TWO','THREE','FOUR'})
    def test_js_dynamic_and_nested(self):
        src = "process.env[key]; obj.process.env.NO; process.env['NOT-VALID']; process.env.YES;"
        self.assertEqual(javascript_keys(src), {'YES'})
    def test_js_template_plain(self):
        src = "const text = `process.env.FAKE`; process.env.YES;"
        self.assertEqual(javascript_keys(src), {'YES'})
    def test_js_escaped_string(self):
        src = r'const s = "escaped \" process.env.NO"; process.env.YES;'
        self.assertEqual(javascript_keys(src), {'YES'})
    def test_duplicate_declarations(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'.env.example').write_text('\ufeffA=first-placeholder\n# A=comment\nexport A = second-placeholder\nB=\n', encoding='utf-8')
            r=audit(p)
            self.assertEqual(r['duplicates'], {'A':[1,3]})
            self.assertEqual(r['unused'], ['A','B'])
            self.assertNotIn('placeholder',str(r))
    def test_duplicate_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'.env.example').write_text('A=one\nA=two\n')
            cmd=[sys.executable,str(Path(__file__).with_name('audit.py')),d,'--json']
            ordinary=subprocess.run(cmd,capture_output=True,text=True)
            strict=subprocess.run(cmd+['--fail-duplicates'],capture_output=True,text=True)
            self.assertEqual(ordinary.returncode,0)
            self.assertEqual(strict.returncode,1)
            self.assertEqual(json.loads(strict.stdout)['duplicates'],{'A':[1,2]})
    def test_template_no_contract_or_values(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'.env').write_text('PRIVATE_KEY=never-disclose')
            (p/'app.py').write_text('import os\nos.getenv("B", "do-not-copy")\nos.getenv("A")')
            (p/'app.js').write_text('process.env.B;process.env.C')
            cmd=[sys.executable,str(Path(__file__).with_name('envref_audit.py')),d,'--template']
            out=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(out.returncode,0)
            self.assertEqual(out.stdout,'A=\nB=\nC=\n')
            self.assertEqual(out.stderr,'')
            self.assertFalse((p/'.env.example').exists())
    def test_template_fails_without_partial_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'app.py').write_text('import os\nos.getenv("A")')
            (p/'broken.py').write_text('def !')
            out=subprocess.run([sys.executable,str(Path(__file__).with_name('envref_audit.py')),d,'--template'],capture_output=True,text=True)
            self.assertEqual(out.returncode,1)
            self.assertEqual(out.stdout,'')
            self.assertIn('broken.py',out.stderr)
    def test_template_conflicting_options(self):
        out=subprocess.run([sys.executable,str(Path(__file__).with_name('envref_audit.py')),'--template','--json'],capture_output=True,text=True)
        self.assertEqual(out.returncode,2)
        self.assertEqual(out.stdout,'')
if __name__=='__main__': unittest.main()
