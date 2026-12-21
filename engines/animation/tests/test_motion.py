import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import godot
import guided
import motion
import stabilize


class Motion(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = {
            "image": "sheet.png",
            "cell": [48, 48],
            "frameCount": 5,
            "loop": True,
            "pivot": [24, 44],
            "fps": 20,
            "frames": [{"rect": [48 * i, 0, 48, 48]} for i in range(5)],
        }
        self.track = {
            "stride": 20,
            "events": [{"kind": "foot_left", "frame": 0, "end": 4, "x": 32, "y": 43}],
        }
        self.frames = []
        for i in range(5):
            im = Image.new("RGBA", (48, 48))
            ImageDraw.Draw(im).rectangle((28 - 4 * i, 8, 36 - 4 * i, 43), fill="red")
            self.frames.append(im)

    def test_stance(self):
        result = motion.analyze(self.data, self.frames, self.track)
        self.assertEqual(result["offsetX"], [0] * 5)
        self.assertEqual(result["warnings"], [])
        self.track["stride"] = 30
        result = motion.analyze(self.data, self.frames, self.track)
        self.assertEqual(result["warnings"][0]["kind"], "foot_slide_px")
        self.assertEqual(result["offsetX"], [4, 2, 0, -2, -4])

    def test_attachment_gap(self):
        self.track["events"].append(
            {"kind": "socket", "frame": 1, "end": 4, "x": 14, "y": 23}
        )
        report = motion.analyze(self.data, self.frames, self.track, require_socket=True)
        self.assertEqual(
            [(w["frame"], w["kind"]) for w in report["warnings"]],
            [(0, "missing_socket")],
        )

    def test_stride_retimes_without_changing_contact(self):
        self.frames[2] = self.frames[1].copy()
        self.frames[3] = self.frames[3].crop((0, 2, 48, 50))
        review = motion.analyze(self.data, self.frames, self.track)
        curve = review["gait"]
        self.assertEqual(curve["y"], [0, 0, 0, 2, 0])
        centers = curve["distance"]
        self.assertEqual(curve["planted"], [True] * 5)
        for i in range(5):
            interval = centers[(i + 1) % 5] - centers[i] + (20 if i == 4 else 0)
            self.assertGreaterEqual(interval, 1.599)
            self.assertLessEqual(interval, 6.401)
            self.assertAlmostEqual(
                centers[i] + curve["x"][i], 4 * i + review["offsetX"][i]
            )
        self.assertLess(max(map(abs, curve["x"])), max(map(abs, review["offsetX"])))

    def test_shared_palette_and_idle_pin(self):
        master = self.root / "master.png"
        self.frames[0].save(master)
        atlas = Image.new("RGBA", (240, 48))
        for i, im in enumerate(self.frames):
            atlas.paste(im, (48 * i, 0))
        atlas.save(self.root / "sheet.png")
        sheet = self.root / "sheet.json"
        sheet.write_text(json.dumps(self.data))
        out = self.root / "corrected"
        stabilize.stabilize(sheet, master, out, colors=8, pin_below=34)
        data, frames = motion.load_sheet(out / "sheet.json")
        for i, im in enumerate(frames):
            self.assertEqual(im.crop((0, 34, 48, 48)), frames[0].crop((0, 34, 48, 48)))
            self.assertEqual(
                im.crop((0, 0, 48, 34)), self.frames[i].crop((0, 0, 48, 34))
            )
            self.assertEqual(list(im.getbbox()), data["frames"][i]["bounds"])
        with self.assertRaises(FileExistsError):
            stabilize.stabilize(sheet, master, out)

    def test_color_cast_and_alpha(self):
        master = Image.new("RGBA", (16, 16), (240, 115, 30, 255))
        shifted = Image.new("RGBA", (16, 16), (216, 107, 25, 127))
        shifted.putpixel((0, 0), (0, 0, 0, 0))
        result = stabilize.Palette(master, 8).apply(shifted)
        self.assertEqual(result.getchannel("A"), shifted.getchannel("A"))
        self.assertEqual(result.getpixel((5, 5)), (240, 115, 30, 127))

    def test_review(self):
        frames = [self.frames[0]] * 4 + [Image.new("RGBA", (48, 48))]
        ImageDraw.Draw(frames[-1]).rectangle((10, 12, 15, 26), fill="blue")
        flags = {
            x["kind"] for x in motion.analyze(self.data, frames, self.track)["warnings"]
        }
        self.assertTrue({"frozen", "palette_drift", "possible_limb_loss"} <= flags)

    def test_roundtrip(self):
        path = self.root / "track.json"
        motion.save_track(path, self.track, self.data)
        with self.assertRaises(FileExistsError):
            motion.save_track(path, self.track, self.data)
        self.assertEqual(motion.read_track(path, self.data), self.track)
        atlas = Image.new("RGBA", (240, 48))
        for i, im in enumerate(self.frames):
            atlas.paste(im, (48 * i, 0))
        atlas.save(self.root / "sheet.png")
        sheet = self.root / "sheet.json"
        sheet.write_text(json.dumps(self.data))
        self.assertEqual(motion.load_sheet(sheet)[1], self.frames)
        (self.root / "project.godot").touch()
        folder = godot.install(sheet, self.root, "Hero", track=path)
        self.assertIn("metadata/motion", (folder / "sprite.tscn").read_text())
        self.assertIn("metadata/gait", (folder / "sprite.tscn").read_text())
        self.assertTrue((folder / "gait.gd").is_file())
        for key, value in [("kind", "bad"), ("x", 48), ("end", 5), ("frame", -1)]:
            bad = dict(
                self.track, events=[dict(self.track["events"][0], **{key: value})]
            )
            with self.assertRaises(ValueError):
                motion.validate(bad, self.data)

    def test_guided(self):
        for i in range(2):
            self.frames[i].convert("RGB").save(self.root / f"{i}.png")
        plan = self.root / "keys.json"
        poses = [
            {"image": "0.png"},
            {"image": "1.png", "steps": 4, "prompt": "punch"},
            {"image": "0.png", "steps": 8, "prompt": "recover"},
        ]
        plan.write_text(json.dumps({"poses": poses, "seed": 30}))
        guided.generate(plan, self.root / "dry", True)
        timeline = json.loads((self.root / "dry/timeline.json").read_text())
        self.assertEqual([p["frame"] for p in timeline["poses"]], [0, 4, 12])
        self.assertEqual(
            json.loads((self.root / "dry/segment-02/workflow.json").read_text())[
                "high"
            ]["inputs"]["noise_seed"],
            31,
        )

        def fake(a):
            a.out.mkdir()
            for j in range(a.frames):
                (a.out / f"{j:03}.png").write_bytes(a.start.read_bytes())

        with patch.object(guided.forge, "animate", fake):
            guided.generate(plan, self.root / "job")
        frames = self.root / "job/frames"
        self.assertEqual(len(list(frames.glob("*.png"))), 13)
        self.assertEqual(
            (frames / "004.png").read_bytes(), (self.root / "1.png").read_bytes()
        )
        poses[2]["steps"] = 7
        plan.write_text(json.dumps({"poses": poses, "seed": 30}))
        with self.assertRaises(ValueError):
            guided.generate(plan, self.root / "bad")
        self.assertFalse((self.root / "bad").exists())
