"""Build standalone Godot projects from the small production art samples."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "docs/images/animation/arcade"
sys.path[:0] = [str(ROOT / "engines" / p) for p in ("animation", "audio/scripts")]

import arcade
import godot

SOUNDS = {
    "breakwater": ["shot", "blast"],
    "moonfall": ["jump", "gem", "unlock"],
    "voltage": ["punch", "hurt"],
    "reef": ["select", "pop", "swap"],
}


def build(name, dest):
    dest.mkdir(parents=True, exist_ok=False)
    art = ART / name
    shutil.copyfile(HERE / "project.godot.in", dest / "project.godot")
    for file in ("main.tscn", "stage.gd"):
        shutil.copyfile(HERE / file, dest / file)
    shutil.copyfile(HERE / (name + ".gd"), dest / "game.gd")
    for file in art.glob("*.png"):
        manifest = file.with_suffix(".json")
        if file.stem == "rook_jab":
            godot.install(
                manifest, dest, file.stem, track=art / "jab.json", attack_fx="impact"
            )
        elif manifest.exists():
            godot.install(manifest, dest, file.stem)
        else:
            shutil.copy(file, dest)
    if name == "breakwater":
        arcade.breakwater.synthesize(dest / "audio")
    else:
        arcade.arrange(name, [[0, key, 180, 1] for key in SOUNDS[name]], dest / "audio")
    print("Built", dest, flush=True)


def check(exe, dest, preview):
    godot.import_project(exe, dest, timeout=180)
    mode = ["--audio-driver", "Dummy"] if preview else ["--headless"]
    flag = "--preview" if preview else "--test"
    result = subprocess.run(
        [exe, *mode, "--path", dest, "--quit-after", "120", "--", flag],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    if (
        result.returncode
        or "ERROR:" in result.stdout
        or "ARCADE PASS" not in result.stdout
    ):
        raise RuntimeError(result.stdout)
    print(flag, dest.name, "passed", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--game", choices=SOUNDS)
    p.add_argument("--test", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--godot", default=os.getenv("ASSETFORGE_GODOT", "godot"))
    args = p.parse_args()
    if (args.test or args.preview) and not shutil.which(args.godot):
        p.error("Supply --godot with the path to Godot 4")
    for name in [args.game] if args.game else SOUNDS:
        dest = args.out.resolve() / name
        build(name, dest)
        if args.test:
            check(args.godot, dest, False)
        if args.preview:
            check(args.godot, dest, True)
