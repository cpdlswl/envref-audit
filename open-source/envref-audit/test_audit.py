import tempfile
import unittest
from pathlib import Path
from audit import audit, python_keys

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
if __name__=='__main__': unittest.main()
