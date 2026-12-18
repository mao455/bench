import shutil,tempfile,unittest
from pathlib import Path
from b2d.lab.core import LAB
from b2d.lab.reach27.prefix_compare import validate_shared_runtime
class PrefixArtifactTests(unittest.TestCase):
 def setUp(self):
  (LAB/'tmp').mkdir(parents=True,exist_ok=True);self.tmp=tempfile.TemporaryDirectory(dir=LAB/'tmp');self.addCleanup(self.tmp.cleanup);self.a=Path(self.tmp.name)/'a';self.a.mkdir();(self.a/'controller.py').write_text('VALUE=0\n');(self.a/'shared.py').write_text('VALUE=1\n');(self.a/'prior.json').write_text('{"radius":0.05}\n');(self.a/'candidate.yaml').write_text('entry: controller.py\ninput_fields: [q, rgb, instruction]\n');self.b=Path(self.tmp.name)/'b';shutil.copytree(self.a,self.b);(self.b/'controller.py').write_text('VALUE=2\n')
 def test_controller_only_change_can_use_shared_dependencies(self):
  self.assertEqual(validate_shared_runtime(self.a,self.b),['controller.py'])
 def test_changed_initial_prior_is_not_hidden_by_python_module_cache(self):
  (self.b/'prior.json').write_text('{"radius":0.06}\n')
  with self.assertRaisesRegex(ValueError,'artifact differs'):validate_shared_runtime(self.a,self.b)
 def test_extra_dependency_requires_isolated_replay(self):
  (self.b/'extra.py').write_text('VALUE=3\n')
  with self.assertRaisesRegex(ValueError,'inventory differs'):validate_shared_runtime(self.a,self.b)
 def test_actual_entry_must_match_tested_controller(self):
  (self.b/'candidate.yaml').write_text('entry: other.py\ninput_fields: [q, rgb, instruction]\n')
  with self.assertRaisesRegex(ValueError,'entry'):validate_shared_runtime(self.a,self.b)
