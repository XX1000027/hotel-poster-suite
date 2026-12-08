import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).parents[1]/'scripts'))
from export_provenance import export_provenance_errors


class ExportEvidenceTests(unittest.TestCase):
    def test_current_and_each_changed_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            files = [root/name for name in ('index.html','out.png','plan.json','photo.jpg','theme.css','font.woff')]
            for file in files: file.write_bytes(b'original')
            def record(file): return {'path':str(file),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
            evidence = {'version':1,'status':'captured','selector':'.poster',
                        **dict(zip(('html','png','plan'),map(record,files[:3]))),
                        'resources':list(map(record,files[3:]))}
            proof = Path(str(files[1])+'.provenance.json')
            self.assertTrue(export_provenance_errors(*files[:3]))
            proof.write_text(json.dumps(evidence))
            self.assertEqual(export_provenance_errors(*files[:3]), [])
            for file in files:
                with self.subTest(file=file.name):
                    file.write_bytes(b'changed')
                    self.assertTrue(export_provenance_errors(*files[:3]))
                    file.write_bytes(b'original')
            files[-1].unlink()
            self.assertTrue(export_provenance_errors(*files[:3]))


if __name__ == '__main__': unittest.main()
