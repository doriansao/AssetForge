import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

ENGINE = Path(__file__).resolve().parents[1]
SAMPLES = ENGINE.parents[1] / "docs/images/animation"
sys.path.insert(0, str(ENGINE))
import capture
import forge
import models
import sheets


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_cli(self, module, *args):
        with patch.object(sys, "argv", [module.__name__] + list(map(str, args))):
            module.main()

    def test_failed_capture_never_publishes_partial_movie(self):
        from types import SimpleNamespace

        args = SimpleNamespace(out=self.root / "clip.mp4", frames=10)

        def failed(a, path, log):
            path.write_bytes(b"partial")
            log.write_text("ERROR: failed")
            raise RuntimeError("failed")

        with patch.object(capture, "_record", failed), self.assertRaises(RuntimeError):
            capture.capture(args)
        self.assertFalse(args.out.exists())
        self.assertTrue(args.out.with_suffix(".godot.log").is_file())

    def test_center_preserves_motion_and_exports_center_pivot(self):
        source = self.root / "fly"
        source.mkdir()
        for i in range(2):
            frame = Image.new("RGBA", (24, 24))
            frame.paste("white", (4, 6 + i * 2, 20, 12 + i * 2))
            frame.save(source / f"{i:03}.png")
        out = self.root / "export"
        self.run_cli(
            sheets,
            "pack",
            source,
            "--key",
            "alpha",
            "--align",
            "center",
            "--cell",
            "24x24",
            "--out",
            out,
        )
        info = json.loads((out / "sheet.json").read_text())
        self.assertEqual(info["pivot"], [12, 12])
        self.assertEqual(
            [f["bounds"] for f in info["frames"]], [[4, 8, 20, 14], [4, 10, 20, 16]]
        )

    def test_canvas_retains_translucency_and_asymmetric_offsets(self):
        source = self.root / "glow"
        source.mkdir()
        frame = Image.new("RGBA", (32, 24))
        frame.paste((20, 170, 255, 57), (5, 7, 12, 11))
        self.assertIn([20, 170, 255], sheets.palette_for([frame], 2).tolist())
        frame.save(source / "000.png")
        out = self.root / "atlas"
        self.run_cli(
            sheets,
            "pack",
            source,
            "--key",
            "alpha",
            "--align",
            "canvas",
            "--cell",
            "32x24",
            "--out",
            out,
        )
        info = json.loads((out / "sheet.json").read_text())
        self.assertEqual(info["pivot"], [16, 12])
        with Image.open(out / "sheet.png") as result:
            self.assertEqual(result.tobytes(), frame.tobytes())
        for cell, padding, scale in [
            ((31, 24), 4, 1),
            ((32, 24), 6, 1),
            ((32, 24), 4, 2),
        ]:
            with self.assertRaises(ValueError):
                sheets.register([frame], cell, "canvas", padding, scale)

    def test_sample_key_preserves_purple_and_clears_internal_plate(self):
        plate = Image.new("RGB", (20, 20), (255, 12, 241))
        plate.paste((144, 36, 226), (3, 3, 17, 17))
        plate.paste((251, 17, 244), (8, 8, 12, 12))
        frame, count, _ = sheets.isolate(plate, "sample", 25, "largest")
        self.assertEqual(count, 1)
        self.assertEqual(frame.getbbox(), (3, 3, 17, 17))
        self.assertEqual(frame.getpixel((4, 4)), (144, 36, 226, 255))
        self.assertEqual(frame.getpixel((9, 9))[3], 0)

    def test_sample_despills_mixed_edges_and_holes_without_erasing_ink(self):
        for matte, fringe in [
            ((250, 30, 230), (135, 25, 125)),
            ((30, 250, 30), (25, 135, 25)),
        ]:
            plate = Image.new("RGB", (24, 24), matte)
            plate.paste((20, 20, 20), (3, 3, 21, 21))
            plate.paste(matte, (10, 10, 14, 14))
            for pt in [(3, 8), (4, 8), (9, 12)]:
                plate.putpixel(pt, fringe)
            keyed, _, _ = sheets.isolate(plate, "sample", 85, "largest")
            for pt in [(3, 8), (4, 8), (9, 12)]:
                r, g, b, alpha = keyed.getpixel(pt)
                self.assertLessEqual(max(r, g, b) - min(r, g, b), 6)
                self.assertTrue(110 <= alpha <= 145)
            self.assertEqual(keyed.getpixel((8, 8)), (20, 20, 20, 255))
            self.assertEqual(keyed.getpixel((11, 11)), (0, 0, 0, 0))

    def test_sample_preserves_solid_purple_to_the_edge_and_neutral_plates(self):
        for matte in [(255, 0, 255), (255, 255, 255)]:
            plate = Image.new("RGB", (24, 24), matte)
            plate.paste((144, 36, 226), (3, 3, 21, 21))
            keyed, _, _ = sheets.isolate(plate, "sample", 25, "largest")
            self.assertEqual(keyed.getpixel((3, 3)), (144, 36, 226, 255))
            self.assertEqual(keyed.getpixel((12, 12)), (144, 36, 226, 255))

    def test_sample_preserves_thin_glyph_without_a_color_reference(self):
        plate = Image.new("RGB", (16, 16), "magenta")
        plate.paste((140, 32, 190), (7, 2, 9, 14))
        keyed, _, _ = sheets.isolate(plate, "sample", 25, "largest")
        self.assertEqual(keyed.getpixel((7, 5)), (140, 32, 190, 255))

    def test_sample_pack_does_not_bake_fringe_into_resized_sprite(self):
        source = self.root / "source"
        source.mkdir()
        plate = Image.new("RGB", (512, 512), (250, 30, 230))
        plate.paste((135, 25, 125), (56, 56, 456, 456))
        plate.paste((20, 20, 20), (60, 60, 452, 452))
        plate.save(source / "000.png")
        out = self.root / "packed"
        self.run_cli(
            sheets, "pack", source, "--key", "sample", "--threshold", 85,
            "--cell", "144x144", "--out", out,
        )
        with Image.open(out / "sheet.png") as sprite:
            self.assertIsNotNone(sprite.getbbox())
            for bg in ("white", "black"):
                preview = Image.new("RGB", sprite.size, bg)
                preview.paste(sprite, mask=sprite)
                r, g, b = preview.split()
                for channel in (r, b):
                    self.assertLessEqual(ImageChops.difference(channel, g).getextrema()[1], 6)

    def test_published_sheets(self):
        manifests = list(SAMPLES.rglob("sheet.json"))
        self.assertEqual(len(manifests), 31)
        for path in manifests:
            with self.subTest(sheet=path.relative_to(SAMPLES)):
                info = json.loads(path.read_text())
                self.assertEqual(info["frameCount"], len(info["frames"]))
                with Image.open(path.parent / info["image"]) as sheet:
                    alpha = sheet.getchannel("A")
                    for frame in info["frames"]:
                        x, y, w, h = frame["rect"]
                        self.assertEqual([w, h], info["cell"])
                        self.assertTrue(
                            0 <= x <= sheet.width - w and 0 <= y <= sheet.height - h
                        )
                        bounds = alpha.crop((x, y, x + w, y + h)).getbbox()
                        self.assertIsNotNone(bounds)
                        self.assertEqual(list(bounds), frame["bounds"])

    def test_gallery(self):
        readme = (ENGINE.parents[1] / "README.md").read_text(encoding="utf-8")
        for bad in ("\xc2\xb7", "\xc3\x97", "\xe2\u20ac", "\ufffd"):
            self.assertNotIn(bad, readme)
        clips = {
            "walk": 18,
            "idle": 24,
            "attack": 25,
            "damage": 17,
            "death": 25,
            "victory": 24,
        }
        for action, count in clips.items():
            preview = SAMPLES / f"party-{action}.gif"
            self.assertIn(preview.name, readme)
            with Image.open(preview) as gif:
                self.assertEqual(gif.n_frames, count)
            for name in forge.CAST:
                with self.subTest(action=action, character=name):
                    folder = SAMPLES / action / name
                    if action == "walk" and name == "knight":
                        folder = SAMPLES / "walk"
                    for file in ("sheet.json", "sheet.png"):
                        self.assertIn(
                            (folder / file).relative_to(ENGINE.parents[1]).as_posix(),
                            readme,
                        )
                    info = json.loads((folder / "sheet.json").read_text())
                    self.assertEqual(
                        info["loop"], action in ("walk", "idle", "victory")
                    )
                    self.assertEqual(info["fps"], 16)
                    self.assertEqual(info["cell"], [96, 88])
                    self.assertEqual(info["pivot"], [48, 84])
                    if action == "walk":
                        with Image.open(SAMPLES / f"stride-{name}.gif") as gif:
                            self.assertEqual(gif.n_frames, info["frameCount"])
                        if name == "knight":
                            self.assertEqual(
                                [f["source"] for f in info["frames"]],
                                list(range(10, 26)),
                            )
                    else:
                        self.assertEqual(info["frameCount"], count)

    def test_upright_party_idle(self):
        # A synchronized bow previously shifted the upper silhouettes 8-11 px.
        for name in ("knight", "wizard", "goblin", "ent"):
            folder = SAMPLES / "idle" / name
            frames = json.loads((folder / "sheet.json").read_text())["frames"]
            centers = []
            with Image.open(folder / "sheet.png") as sheet:
                alpha = sheet.getchannel("A")
                for frame in frames:
                    x, y, w, h = frame["rect"]
                    upper = alpha.crop((x, y, x + w, y + h // 2))
                    counts = upper.resize((w, 1), Image.Resampling.BOX)
                    weights = list(counts.tobytes())
                    centers.append(
                        sum(i * v for i, v in enumerate(weights)) / sum(weights)
                    )
            self.assertLess(max(centers) - min(centers), 2, name)

    def test_lion_stride(self):
        folder = SAMPLES / "walk/lion"
        info = json.loads((folder / "sheet.json").read_text())
        # The banner used to drop two frames from the lion's stride.
        with Image.open(SAMPLES / "party-walk.gif") as banner:
            self.assertEqual(info["frameCount"], banner.n_frames)
        with Image.open(folder / "sheet.png") as sheet:
            alpha = sheet.getchannel("A")
            for i, frame in enumerate(info["frames"]):
                x, y, w, _ = frame["rect"]
                # This particular right-facing lion lost rear ground contact
                # for three frames. Check the rear half at its paw baseline.
                baseline = y + info["pivot"][1]
                rear = alpha.crop((x, baseline - 3, x + w // 2 - 2, baseline))
                self.assertGreaterEqual(
                    rear.histogram()[255], 8, f"rear contact, frame {i}"
                )

    def test_real_walk(self):
        out = self.root / "walk"
        self.run_cli(
            sheets,
            "pack",
            SAMPLES / "input",
            "--key",
            "magenta",
            "--parts",
            "largest",
            "--loop",
            "--colors",
            24,
            "--out",
            out,
        )
        with Image.open(out / "sheet.png") as s:
            self.assertEqual(s.size, (768, 176))
            self.assertEqual(s.mode, "RGBA")
            self.assertLessEqual(len(s.getcolors()), 25)
            info = json.loads((out / "sheet.json").read_text())
            self.assertEqual(info["frameCount"], 16)
            self.assertTrue(info["loop"])
            for f in info["frames"]:
                x, y, w, h = f["rect"]
                box = s.crop((x, y, x + w, y + h)).getbbox()
                self.assertEqual(box[3], 84)
                self.assertGreater(min(box[0], box[1], w - box[2]), 0)
            with Image.open(out / "preview-4x.gif") as gif:
                self.assertEqual(gif.n_frames, 16)
        other = self.root / "other"
        self.run_cli(
            sheets,
            "pack",
            SAMPLES / "input",
            "--key",
            "magenta",
            "--parts",
            "largest",
            "--palette",
            out / "palette.json",
            "--out",
            other,
        )
        with Image.open(out / "sheet.png") as a, Image.open(other / "sheet.png") as b:
            self.assertIsNone(ImageChops.difference(a, b).getbbox(alpha_only=False))

    def test_grid_and_fixed_motion(self):
        source = self.root / "frames"
        source.mkdir()
        for i in range(3):
            image = Image.new("RGB", (32, 32), "magenta")
            ImageDraw.Draw(image).rectangle(
                (10, 12 - i * 2, 21, 27 - i * 2), fill="lime"
            )
            image.save(self.root / "a.png")
            self.run_cli(
                sheets,
                "grid",
                *([self.root / "a.png"] * 4),
                "--out",
                source / f"{i}.png",
            )
        out = self.root / "atlas"
        self.run_cli(
            sheets,
            "pack",
            source,
            "--grid",
            "2x2",
            "--key",
            "magenta",
            "--align",
            "fixed",
            "--stop",
            2,
            "--out",
            out,
        )
        for j in range(4):
            d = json.loads((out / f"subject-{j}/sheet.json").read_text())
            self.assertFalse(d["loop"])
            self.assertEqual(d["frameCount"], 2)
            self.assertLess(d["frames"][1]["bounds"][3], d["frames"][0]["bounds"][3])
        with self.assertRaises(ValueError):
            self.run_cli(
                sheets, "pack", source, "--out", self.root / "invalid", "--key", "alpha"
            )

    def test_matte_and_reject_empty(self):
        src = Image.new("RGBA", (32, 32))
        ImageDraw.Draw(src).rectangle((6, 6, 25, 25), fill="blue")
        src.putpixel((1, 1), (255, 0, 0, 255))
        im, n, removed = sheets.isolate(src, "alpha", 25, "largest")
        self.assertEqual((im.getbbox(), n, removed), ((6, 6, 26, 26), 1, 1))
        with self.assertRaises(ValueError):
            sheets.isolate(Image.new("RGB", (16, 16), "lime"), "green", 25, "auto")

    def test_reference_graph_and_recipes(self):
        with patch.object(
            forge.requests, "post", side_effect=AssertionError("offline")
        ):
            self.run_cli(
                forge,
                "concept",
                "--reference",
                SAMPLES / "knight.png",
                "--prompt",
                "wizard",
                "--dry-run",
                "--out",
                self.root / "concept",
            )
            g = json.loads((self.root / "concept/workflow.json").read_text())
            for side, initial in [("negative", "negative"), ("positive", "text")]:
                ref = g["guide"]["inputs"][side][0]
                self.assertEqual(g[ref]["inputs"]["conditioning"], [initial, 0])
            for key, r in forge.RECIPES.items():
                end = (
                    []
                    if r["start"] == r["end"]
                    else ["--end", SAMPLES / (r["end"] + ".png")]
                )
                self.run_cli(
                    forge,
                    "animate",
                    SAMPLES / (r["start"] + ".png"),
                    *end,
                    "--recipe",
                    key,
                    "--dry-run",
                    "--out",
                    self.root / key,
                )
                g = json.loads((self.root / key / "workflow.json").read_text())
                self.assertEqual(g["video"]["inputs"]["length"], r["frames"])
                self.assertEqual(
                    g["video"]["inputs"]["end_image"][0], "end" if end else "start"
                )
                self.assertEqual(
                    g["high"]["inputs"]["noise_seed"], g["low"]["inputs"]["noise_seed"]
                )
                self.assertEqual(g["low"]["inputs"]["latent_image"], ["high", 0])

    def test_cast(self):
        for name, preset in forge.CAST.items():
            reference = (
                [] if name == "knight" else ["--reference", SAMPLES / "knight.png"]
            )
            self.run_cli(
                forge,
                "concept",
                "--character",
                name,
                *reference,
                "--dry-run",
                "--out",
                self.root / name,
            )
            g = json.loads((self.root / name / "workflow.json").read_text())
            self.assertEqual(g["noise"]["inputs"]["noise_seed"], preset["seed"])
            self.assertEqual(g["text"]["inputs"]["text"], preset["prompt"])
            self.assertEqual("reference" in g, bool(reference))
            self.assertTrue((SAMPLES / (name + ".png")).is_file())

    def test_model_coverage(self):
        files = {
            Path(i["path"]).name
            for i in json.loads((ENGINE / "models.json").read_text())
        }
        self.assertEqual(
            files,
            {
                value
                for f in (ENGINE / "workflows").glob("*.json")
                for n in json.loads(f.read_text()).values()
                for value in n["inputs"].values()
                if isinstance(value, str) and value.endswith(".safetensors")
            },
        )

    def test_download_resume(self):
        content = b"abcdef"
        item = {
            "path": "test.safetensors",
            "bytes": len(content),
            "url": "https://example.invalid",
            "sha256": hashlib.sha256(content).hexdigest(),
        }
        target = self.root / item["path"]
        part = target.with_suffix(".safetensors.part")
        part.write_bytes(content[:2])
        with patch.object(models.requests, "get") as get:
            response = get.return_value.__enter__.return_value
            response.status_code = 206
            response.headers = {"Content-Range": "bytes 2-5/6"}
            response.iter_content.return_value = [content[2:]]
            models.install(self.root, item, "download")
            self.assertEqual(get.call_args.kwargs["headers"], {"Range": "bytes=2-"})
        self.assertFalse(part.exists())
        self.assertEqual(target.read_bytes(), content)

    def test_prep_and_contact(self):
        plate = self.root / "pose.png"
        self.run_cli(
            sheets,
            "prepare",
            SAMPLES / "knight.png",
            "--key",
            "magenta",
            "--background",
            "magenta",
            "--out",
            plate,
        )
        with Image.open(plate) as im:
            self.assertEqual(im.size, (1024, 832))
            self.assertEqual(im.getpixel((0, 0)), (255, 0, 255))
        self.run_cli(
            sheets, "contact", SAMPLES / "input", "--out", self.root / "contact.png"
        )
        with self.assertRaises(FileExistsError):
            self.run_cli(
                sheets,
                "prepare",
                SAMPLES / "knight.png",
                "--key",
                "magenta",
                "--background",
                "magenta",
                "--out",
                plate,
            )

    def test_existing_weights_preserved(self):
        content = b"example"
        entry = {
            "path": "weight",
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
        file = self.root / "weight"
        file.write_bytes(content)
        self.assertEqual(models.install(self.root, entry, "download"), 0)
        file.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            models.install(self.root, entry, "download")
        self.assertEqual(file.read_bytes(), b"changed")


if __name__ == "__main__":
    unittest.main()
