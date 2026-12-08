import tempfile
import unittest
from pathlib import Path
from audit import audit, python_keys, compare_baseline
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
if __name__=='__main__': unittest.main()
