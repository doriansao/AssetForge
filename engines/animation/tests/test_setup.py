import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import setup_ai as ai


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(ai, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, COMFY_URL="http://localhost:8188"))
        self.run_cmd = self.enterContext(patch.object(ai, "run"))
        self.client = self.enterContext(patch.object(ai, "client"))
        self.server = self.enterContext(patch.object(ai, "install_server"))
        self.port = self.enterContext(patch.object(ai, "listening", return_value=False))
        self.device = self.enterContext(patch.object(ai, "gpu", return_value="GPU"))
        self.enterContext(patch("builtins.print"))
        (self.root / ai.ENGINE).mkdir(parents=True)
        (self.root / ai.ENGINE / "models.json").write_text(
            json.dumps(
                [
                    {"path": "art", "group": "concept", "bytes": 4},
                    {"path": "motion", "group": "motion", "bytes": 6},
                ]
            )
        )

    def invoke(self, *args):
        with patch.object(sys, "argv", ["setup_ai", "--group", "concept", *args]):
            ai.main()

    def test_dry_run(self):
        self.invoke()
        self.client.assert_not_called()
        self.run_cmd.assert_not_called()
        self.server.assert_not_called()

    def test_endpoint(self):
        for url in [
            "http://remote:8188",
            "http://127.0.0.1:8188/path",
            "http://user@localhost:8188",
            "http://localhost:0",
        ]:
            with self.assertRaises(ValueError):
                ai.endpoint(url)

    def test_existing_service(self):
        self.port.return_value = True
        self.device.return_value = ""
        self.invoke("--install", "--start", "--download")
        self.server.assert_not_called()
        self.run_cmd.assert_called_once_with(
            ai.PY, ai.ENGINE / "forge.py", "doctor", "--group", "concept"
        )

    def test_no_gpu(self):
        self.device.return_value = ""
        with self.assertRaises(SystemExit), patch("sys.stderr"):
            self.invoke("--install", "--download")
        self.client.assert_not_called()
        self.run_cmd.assert_not_called()

    def test_partial(self):
        part = self.root / "art.part"
        part.write_bytes(b"ab")
        self.assertEqual(ai.inventory(self.root, "concept"), (2, 1))
        self.assertEqual(ai.inventory(self.root, "all"), (8, 2))
        part.write_bytes(b"abcd")
        self.assertEqual(ai.inventory(self.root, "concept"), (0, 1))
        with patch.object(ai, "server_command", return_value=["server"]):
            self.invoke(
                "--install", "--models", str(self.root), "--download", "--start"
            )
        self.run_cmd.assert_any_call(
            ai.PY,
            ai.ENGINE / "models.py",
            "download",
            self.root.resolve(),
            "--group",
            "concept",
        )
        self.run_cmd.assert_called_with("server")

    def test_preserve_mismatch(self):
        for name in ("art.part", "art"):
            path = self.root / name
            path.write_bytes(b"unexpected")
            with self.assertRaises(ValueError):
                ai.inventory(self.root, "concept")
            self.assertEqual(path.read_bytes(), b"unexpected")

    def test_no_implicit_download(self):
        with self.assertRaises(SystemExit):
            self.invoke("--install", "--start")
        self.run_cmd.assert_called_once_with(
            ai.PY,
            ai.ENGINE / "models.py",
            "plan",
            (ai.SERVER / "models").resolve(),
            "--group",
            "concept",
        )
