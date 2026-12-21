import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
SAMPLE = ENGINE.parents[1] / "docs/images/animation/attack/knight"
sys.path.insert(0, str(ENGINE))
import godot
import motion

GODOT = os.environ.get("ASSETFORGE_GODOT") or shutil.which("godot")


class AttackEffects(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        (self.project / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="FX test"\n'
        )
        self.sheet = SAMPLE / "sheet.json"
        self.track = SAMPLE / "contacts.json"
        self.data, self.frames = motion.load_sheet(self.sheet)
        self.events = motion.read_track(self.track, self.data)

    def test_compile_both_modes_and_default(self):
        self.assertEqual(motion.blade_samples(self.events)["12"], [85, 81, 57, 59])
        for mode in ["blade", "impact", None]:
            folder = godot.install(
                self.sheet,
                self.project,
                mode or "plain",
                hit_radius=5,
                track=self.track,
                attack_fx=mode,
            )
            scene = (folder / "sprite.tscn").read_text()
            self.assertEqual((folder / "attack_fx.gd").is_file(), bool(mode))
            self.assertEqual('name="AttackFX"' in scene, bool(mode))
            self.assertEqual("blade = " in scene, mode == "blade")
            self.assertIn('name="Hitbox"', scene)

    def test_validate_before_install(self):
        for mode, track in [("blade", None), ("impact", None), ("unknown", self.track)]:
            with self.assertRaises(ValueError):
                godot.install(
                    self.sheet, self.project, "test", track=track, attack_fx=mode
                )
        file = self.project / "bad.json"
        file.write_text(json.dumps({"stride": 0, "events": []}))
        for mode in ["blade", "impact"]:
            with self.assertRaises(ValueError):
                godot.install(
                    self.sheet, self.project, "test", track=file, attack_fx=mode
                )
        self.assertFalse((self.project / "assetforge").exists())

    def test_invalid_blade_pairs(self):
        base, tip, *rest = self.events["events"]
        for markers in [
            [base, tip],
            [base, *rest],
            [base, tip, base, *rest],
            [base, dict(tip, x=base["x"], y=base["y"]), *rest],
        ]:
            track = {"stride": 0, "events": markers}
            with self.assertRaises(ValueError):
                motion.blade_samples(track)
            flags = motion.analyze(self.data, self.frames, track)["warnings"]
            self.assertIn("invalid_blade", [w["kind"] for w in flags])

    @unittest.skipUnless(
        GODOT, "Set ASSETFORGE_GODOT to run the Godot integration test"
    )
    def test_runtime(self):
        for mode in ("blade", "impact"):
            godot.install(
                self.sheet,
                self.project,
                mode,
                hit_radius=4,
                track=self.track,
                attack_fx=mode,
            )
        shutil.copyfile(ENGINE / "tests" / "attack_probe.gd", self.project / "probe.gd")
        godot.import_project(GODOT, self.project, timeout=60)
        process = subprocess.run(
            [
                GODOT,
                "--headless",
                "--path",
                self.project,
                "--script",
                "probe.gd",
                "--quit-after",
                "10",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertNotIn("ERROR:", process.stdout)
        self.assertIn("Attack checks passed", process.stdout)
