import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import banks
import capture
import godot


class Production(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.im = Image.new("RGBA", (32, 32))
        self.im.paste((128, 125, 220, 255), (5, 13, 27, 18))
        self.im.paste((250, 250, 250, 255), (13, 4, 19, 27))
        self.im.save(self.root / "source.png")
        (self.root / "project.godot").touch()

    def test_editor_import_failure_handling(self):
        complete = (
            "\x1b[92m[ DONE ]\x1b[39m \x1b[1mreimport\x1b[22m\n"
            "\x1b[92m[ DONE ]\x1b[39m \x1b[1mloading_editor_layout\x1b[22m"
        )
        crash = subprocess.CompletedProcess([], 0xC0000005, complete)
        ok = subprocess.CompletedProcess([], 0, "")
        with (
            patch.object(sys, "stderr"),
            patch.object(subprocess, "run", side_effect=[crash, ok]) as run,
        ):
            godot.import_project("godot", self.root)
            self.assertEqual(run.call_count, 2)
        for results, error in [
            ([crash, crash], subprocess.CalledProcessError),
            (
                [subprocess.CompletedProcess([], 0xC0000005, "")],
                subprocess.CalledProcessError,
            ),
            (
                [subprocess.CompletedProcess([], 1, complete)],
                subprocess.CalledProcessError,
            ),
            (
                [subprocess.CompletedProcess([], 0, "SCRIPT ERROR: failed")],
                RuntimeError,
            ),
        ]:
            with (
                patch.object(sys, "stderr"),
                patch.object(subprocess, "run", side_effect=results) as run,
                self.assertRaises(error),
            ):
                godot.import_project("godot", self.root)
            self.assertEqual(run.call_count, len(results))

    def test_bank_and_import(self):
        with patch.object(
            sys,
            "argv",
            [
                "banks",
                str(self.root / "source.png"),
                "--steps",
                "1",
                "--out",
                str(self.root / "views"),
            ],
        ):
            banks.main()
        atlas = self.root / "views" / "atlas"
        manifest = atlas / "sheet.json"
        data = json.loads(manifest.read_text())
        self.assertEqual(data["angles"], [-42, 0, 42])
        with Image.open(atlas / "sheet.png") as sheet:
            self.assertEqual(sheet.crop((32, 0, 64, 32)).tobytes(), self.im.tobytes())
            self.assertNotEqual(
                sheet.crop((0, 0, 32, 32)).tobytes(),
                sheet.crop((64, 0, 96, 32)).tobytes(),
            )
        folder = godot.install(manifest, self.root, "jet", 6)
        scene = (folder / "sprite.tscn").read_text()
        self.assertIn("offset = Vector2(-16, -16)", scene)
        self.assertIn("radius = 6", scene)
        self.assertIn("frame = 1", scene)
        self.assertEqual(
            (folder / "frames.tres").read_text().count('type="AtlasTexture"'), 3
        )
        with self.assertRaises(FileExistsError):
            godot.install(manifest, self.root, "jet")
        with self.assertRaises(ValueError):
            godot.install(manifest, self.root, "../other")
        data["frames"][0]["rect"][0] = -1
        manifest.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            godot.install(manifest, self.root, "broken")

    def test_depth_validation(self):
        with self.assertRaises(ValueError):
            banks.relief(self.im, Image.new("L", (32, 16)))
        with self.assertRaises(ValueError):
            banks.render(self.im, banks.relief(self.im), 90, 4)

    def test_capture_rejects_truncation_or_missing_audio(self):
        stream = {
            "codec_type": "video",
            "nb_frames": "60",
            "width": 100,
            "height": 200,
            "duration": "1.000",
        }
        with patch.object(
            capture.subprocess,
            "check_output",
            return_value=json.dumps({"streams": [stream]}),
        ):
            capture.check_video("clip", 60, 60, 100, 200, False)
            with self.assertRaises(RuntimeError):
                capture.check_video("clip", 61, 60, 100, 200, False)
            with self.assertRaises(RuntimeError):
                capture.check_video("clip", 60, 60, 100, 200, True)
