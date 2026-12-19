import tempfile,unittest
from pathlib import Path
from b2d.lab.core import LabError
from b2d.lab.golf27.candidate_preflight import manifest

class ProductionManifest(unittest.TestCase):
    def test_missing_manifest_and_input_expansion_fail(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with self.assertRaises(FileNotFoundError):manifest(p)
            (p/'controller.py').write_text('')
            (p/'candidate.yaml').write_text('entry: controller.py\ninput_fields: [q, rgb, instruction, truth]\n')
            with self.assertRaises(LabError):manifest(p)
            (p/'candidate.yaml').write_text('entry: controller.py\ninput_fields: [q, rgb, instruction]\n')
            self.assertEqual(manifest(p)[1],p/'controller.py')
