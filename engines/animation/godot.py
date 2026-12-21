"""Install an AssetForge atlas as a Godot 4 SpriteFrames resource and AnimatedSprite2D scene."""

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

if __package__:
    from .motion import analyze, blade_samples, load_sheet, read_track
else:
    from motion import analyze, blade_samples, load_sheet, read_track


def install(manifest, project, name, hit_radius=None, track=None, attack_fx=None):
    if attack_fx not in (None, "impact", "blade"):
        raise ValueError("Unknown attack effect")
    if attack_fx and track is None:
        raise ValueError("Attack effects require --track")
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name):
        raise ValueError("Invalid resource name")
    if not (project / "project.godot").is_file():
        raise ValueError("Expected a Godot project")
    data = json.loads(manifest.read_text())
    source = manifest.parent / data["image"]
    if source.resolve().parent != manifest.parent.resolve():
        raise ValueError("Expected local atlas")
    with Image.open(source) as image:
        w, h = image.size
    fps = float(data["fps"])
    frames = data["frames"]
    if (
        not frames
        or len(frames) != data["frameCount"]
        or not math.isfinite(fps)
        or fps <= 0
    ):
        raise ValueError("Invalid timing or frame count")
    px, py = map(int, data["pivot"])
    root = f"res://assetforge/{name}"
    folder = project / "assetforge" / name
    lines = [
        '[gd_resource type="SpriteFrames" format=3]',
        "",
        f'[ext_resource type="Texture2D" path="{root}/atlas.png" id="1"]',
        "",
    ]
    sequence = []
    for i, frame in enumerate(frames):
        x, y, r, b = map(int, frame["rect"])
        if (
            min(x, y) < 0
            or min(r, b) <= 0
            or x + r > w
            or y + b > h
            or [r, b] != data["cell"]
        ):
            raise ValueError(f"Invalid frame {i}")
        lines.extend(
            [
                f'[sub_resource type="AtlasTexture" id="f{i}"]',
                'atlas = ExtResource("1")',
                f"region = Rect2({x}, {y}, {r}, {b})",
                "filter_clip = true",
                "",
            ]
        )
        sequence.append(f'{{"duration": 1.0, "texture": SubResource("f{i}")}}')
    lines.extend(
        [
            "[resource]",
            'animations = [{"frames": [' + ", ".join(sequence) + "],",
            '"loop": '
            + json.dumps(bool(data["loop"]))
            + ', "name": &"default", "speed": '
            + str(fps)
            + "}]",
        ]
    )
    scene = [
        "[gd_scene format=3]",
        f'[ext_resource type="SpriteFrames" path="{root}/frames.tres" id="1"]',
        f'[node name="{name}" type="AnimatedSprite2D"]',
        "texture_filter = 1",
        'sprite_frames = ExtResource("1")',
        "centered = false",
        f"offset = Vector2({-px}, {-py})",
    ]
    if "angles" in data:
        angles = list(map(float, data["angles"]))
        if len(angles) != len(frames) or not all(map(math.isfinite, angles)):
            raise ValueError("Invalid angles")
        scene.extend(
            [
                f"frame = {min(range(len(angles)), key=lambda i: abs(angles[i]))}",
                "metadata/angles = " + json.dumps(angles),
            ]
        )
    elif len(frames) > 1:
        scene.append('autoplay = "default"')
    if track is not None:
        events = read_track(track, data)
        scene.append("metadata/motion = " + json.dumps(events, allow_nan=False))
        if events["stride"] > 0:
            curve = analyze(data, load_sheet(manifest)[1], events)["gait"]
            scene.append("metadata/gait = " + json.dumps(curve, allow_nan=False))
    if attack_fx:
        if attack_fx == "blade":
            samples = blade_samples(events)
        elif not any(e["kind"] == "impact" for e in events["events"]):
            raise ValueError("Impact effects need an impact marker")
        scene.insert(
            2, f'[ext_resource type="Script" path="{root}/attack_fx.gd" id="2"]'
        )
        scene.extend(
            [
                '[node name="AttackFX" type="Node2D" parent="."]',
                'script = ExtResource("2")',
            ]
        )
        if attack_fx == "blade":
            scene.extend(
                ["show_behind_parent = true", "blade = " + json.dumps(samples)]
            )
    if hit_radius is not None:
        radius = float(hit_radius)
        if not math.isfinite(radius) or radius <= 0:
            raise ValueError("Invalid radius")
        scene.insert(
            3 if attack_fx else 2,
            '[sub_resource type="CircleShape2D" id="hit"]\nradius = ' + str(radius),
        )
        scene.extend(
            [
                '[node name="Hitbox" type="Area2D" parent="."]',
                '[node name="Shape" type="CollisionShape2D" parent="Hitbox"]',
                'shape = SubResource("hit")',
            ]
        )
    folder.mkdir(parents=True, exist_ok=False)
    if attack_fx:
        shutil.copyfile(
            Path(__file__).with_name("attack_fx.gd"), folder / "attack_fx.gd"
        )
    if track is not None and events["stride"] > 0:
        shutil.copyfile(Path(__file__).with_name("gait.gd"), folder / "gait.gd")
    shutil.copyfile(source, folder / "atlas.png")
    (folder / "frames.tres").write_text("\n".join(lines) + "\n")
    (folder / "sprite.tscn").write_text("\n".join(scene) + "\n")
    return folder


def import_project(exe, project, timeout=None):
    """Retry only the observed Windows editor crash after a completed import."""
    cmd = [exe, "--headless", "--path", project, "--import"]
    for attempt in range(2):
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        # Godot emits ANSI styles around individual progress labels even in pipes.
        log = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout)
        if "ERROR:" in log:
            raise RuntimeError(log)
        if result.returncode == 0:
            return
        if (
            attempt == 0
            and result.returncode == 0xC0000005
            and "[ DONE ] reimport" in log
            and "[ DONE ] loading_editor_layout" in log
        ):
            print(log, file=sys.stderr)
            print(
                "Godot exited with 0xC0000005 after import. Retrying once.",
                file=sys.stderr,
            )
            continue
        print(log, file=sys.stderr)
        result.check_returncode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("project", type=Path)
    p.add_argument("name")
    p.add_argument("--hit-radius", type=float)
    p.add_argument("--track", type=Path, help="Contact editor event JSON")
    p.add_argument(
        "--attack-fx",
        choices=("impact", "blade"),
        help="Attach Godot hit effects or a tracked blade trail",
    )
    p.add_argument(
        "--godot", help="Godot executable to run the headless asset importer"
    )
    a = p.parse_args()
    print(install(a.manifest, a.project, a.name, a.hit_radius, a.track, a.attack_fx))
    if a.godot:
        import_project(a.godot, a.project)


if __name__ == "__main__":
    main()
