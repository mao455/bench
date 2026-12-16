"""No network access. Use a simulated HF listing to test path selection."""
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import io
from contextlib import redirect_stdout
import unittest
from unittest.mock import patch
from b2d import fetch


class FakeHub:
    def __init__(self, **kwargs): pass
    def repo_info(self, repo_id, repo_type):
        return SimpleNamespace(sha="revision123")

    def list_repo_tree(self, repo_id, repo_type, path_in_repo, revision, recursive):
        folder = path_in_repo or ""
        if repo_id.endswith("policy_ckpt"):
            names = ["policy_best.ckpt", "dataset_stats.pkl", "policy_last.ckpt", "bs512_ep300.ckpt"]
        elif repo_id.endswith("teleopdata"):
            names = ["episode_000.hdf5", "episode_000_1.hdf5", "episode_manifest.json"]
        else:
            names = ["Robots_p/arm.usd"]
        for name in names:
            yield SimpleNamespace(path=str(Path(folder) / name), size=4)


def download(repo_id, repo_type, filename, revision, local_dir, **kwargs):
    dest = Path(local_dir) / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"test")
    return dest


class FetchTest(unittest.TestCase):
    def test_filtered_download(self):
        hub = SimpleNamespace(HfApi=FakeHub,hf_hub_download=download)
        with TemporaryDirectory() as tmp, patch.dict("sys.modules", {"huggingface_hub":hub}), redirect_stdout(io.StringIO()):
            root = Path(tmp)
            argv = ["fetch", "--root",tmp,"--tasks","12","27","34"]
            with patch("sys.argv",argv+["--probe"]):
                fetch.main()
            self.assertFalse((root/"policy_ckpt").exists())
            with patch("sys.argv",argv+["--fetch"]):
                fetch.main()
            self.assertEqual(len(list(root.rglob("*.ckpt"))),4)
            self.assertEqual(len(list(root.rglob("*.pkl"))),3)
            self.assertEqual(len(list(root.rglob("*.hdf5"))),6)
            self.assertEqual(len(list(root.rglob("*.usd"))),1)
            self.assertFalse(list(root.rglob("policy_last.ckpt")))
