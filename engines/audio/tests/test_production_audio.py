import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import arcade
import doctor
import timeline


class AudioTools(unittest.TestCase):
    def test_arcade_presets(self):
        with tempfile.TemporaryDirectory() as tmp:
            scores = Path(__file__).resolve().parents[3] / "docs/animation/scores"
            for preset, count in (
                ("moonfall", 118),
                ("voltage", 83),
                ("reef", 65),
                ("breakwater", 198),
            ):
                folder = Path(tmp) / preset
                events = json.loads((scores / f"{preset}.json").read_text())
                arcade.generate(preset, events, folder)
                audio, rate = sf.read(folder / "mix.wav")
                self.assertEqual(rate, 44100)
                self.assertEqual(audio.shape, (30 * rate, 2))
                self.assertTrue(0.1 < np.max(np.abs(audio)) < 1)
                markers = json.loads((folder / "mix.markers.json").read_text())
                self.assertEqual(markers["cues"], count)
                self.assertTrue((folder / "audio/theme.wav").is_file())
                with self.assertRaises(FileExistsError):
                    arcade.generate(preset, [], folder)

    def test_unknown_cue_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bad"
            with self.assertRaises(ValueError):
                arcade.generate("moonfall", [[12, "missing", 270, 1]], dest)
            self.assertFalse(dest.exists())

    def test_pins_and_installer_order(self):
        pins = doctor.requirements()
        self.assertEqual([], doctor.mismatches(pins))
        pins["torch"] = "2.4.0+cpu"
        self.assertEqual(["torch==2.4.0+cu121"], doctor.mismatches(pins))
        with (
            patch.object(doctor, "run", return_value="pip"),
            patch.object(doctor.subprocess, "run") as calls,
        ):
            doctor.install(
                "python", ["audiocraft==1.3.0", "numpy==1.26.4", "torch==2.4.0+cu121"]
            )
            cmds = [item.args[0] for item in calls.call_args_list]
            self.assertEqual(cmds[0][-1], "torch==2.4.0+cu121")
            self.assertEqual(cmds[-1][-2:], ["--no-deps", "audiocraft==1.3.0"])

    def test_timeline_grid_cues_and_export(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            sf.write(base / "click.wav", np.ones(1000) * 0.5, 44100)
            (base / "events.json").write_text(json.dumps([[15, "shot", 100, 1]]))
            clip = {"file": "click.wav", "length": 0.01, "fade_in": 0, "fade_out": 0}
            doc = {
                "duration": 1,
                "bpm": 120,
                "fps": 60,
                "width": 100,
                "events": "events.json",
                "sounds": {"shot": clip},
                "clips": [dict(clip, beat=1)],
            }
            data, meta = timeline.render(doc, base)
            self.assertEqual(data.shape, (44100, 2))
            self.assertEqual(meta["beats"], [0, 0.5])
            self.assertEqual(meta["cues"], 1)
            self.assertEqual(np.flatnonzero(data[:, 0])[0], 11025)
            self.assertGreater(data[11025, 1], data[11025, 0])
            self.assertEqual(data[22050, 1], data[22050, 0])
            self.assertGreater(data[22050, 0], 0)
            out = base / "mix.wav"
            timeline.export(doc, base, out)
            self.assertEqual(sf.info(out).frames, 44100)
            with self.assertRaises(FileExistsError):
                timeline.export(doc, base, out)
            with self.assertRaises(ValueError):
                timeline.beats(dict(doc, bpm=0))

    def test_tail_analysis(self):
        x = np.zeros((44100, 1))
        x[22050:] = np.random.default_rng(7).normal(size=(22050, 1))
        self.assertEqual(timeline.tail_flags(x), [(0, "quiet"), (0.5, "noise-like")])
