"""Set up or verify the CPU sprite client and optional Godot video path."""

import argparse
import array
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path("engines/animation")
CLIENT = ROOT / ".cache/sprites"
PY = CLIENT / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def client(video, install):
    if install and not CLIENT.exists():
        if sys.version_info[:2] != (3, 12):
            raise SystemExit(
                "Use Python 3.12 to create the client. See docs/animation/INSTALL.md."
            )
        run(sys.executable, "-m", "venv", CLIENT)
    if not PY.is_file() or not (CLIENT / "pyvenv.cfg").is_file():
        raise SystemExit(
            f"Missing client at {CLIENT}. Use --install on a fresh checkout."
        )
    run(
        PY,
        "-c",
        "import sys; print(sys.executable, sys.version); "
        "sys.exit(0 if sys.version_info[:2] == (3,12) and sys.prefix != sys.base_prefix "
        "else 'Expected an isolated Python 3.12 client')",
    )
    if install:
        req = "requirements-video.txt" if video else "requirements.txt"
        run(
            PY,
            "-m",
            "pip",
            "install",
            "-r",
            ENGINE / req,
            "-c",
            ENGINE / "constraints-312.txt",
        )
    run(PY, "-m", "pip", "check")
    imports = "import cv2, numpy, PIL, requests" + (", soundfile" if video else "")
    run(PY, "-c", imports)


def check_video_tools(godot, capture=True):
    exe = shutil.which(godot or "godot")
    if not exe:
        raise SystemExit("Godot 4 missing. Supply --godot PATH or ASSETFORGE_GODOT.")
    version = subprocess.check_output([exe, "--version"], text=True).strip()
    if not version.startswith("4."):
        raise SystemExit(f"Godot 4 required, found {version}")
    print("Godot", version, exe, flush=True)
    os.environ["ASSETFORGE_GODOT"] = str(Path(exe).resolve())
    if not capture:
        return os.environ["ASSETFORGE_GODOT"]
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"Missing {tool} on PATH. See docs/animation/INSTALL.md.")
        print(subprocess.check_output([tool, "-version"], text=True).splitlines()[0])
    encoders = subprocess.check_output(
        ["ffmpeg", "-hide_banner", "-encoders"], text=True
    )
    for codec in ("libx264", "aac"):
        if not any(line.split()[1:2] == [codec] for line in encoders.splitlines()):
            raise SystemExit(f"FFmpeg needs the {codec} encoder")
    return os.environ["ASSETFORGE_GODOT"]


def replay(dest, exe, frames):
    game = dest / "game"
    game.mkdir()
    (game / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="AssetForge check"\n'
        'run/main_scene="res://main.tscn"\n[display]\n'
        "window/size/viewport_width=540\nwindow/size/viewport_height=960\n"
        '[rendering]\nrenderer/rendering_method="gl_compatibility"\n'
    )
    (game / "main.tscn").write_text(
        "[gd_scene load_steps=2 format=3]\n"
        '[ext_resource type="PackedScene" path="res://assetforge/Walk/sprite.tscn" id="1"]\n'
        '[node name="Stage" type="Node2D"]\n'
        '[node name="Walk" parent="." instance=ExtResource("1")]\n'
        "position = Vector2(270, 648)\nscale = Vector2(4, 4)\n"
    )
    run(PY, ENGINE / "godot.py", dest / "walk/sheet.json", game, "Walk", "--godot", exe)
    events = dest / "events.json"
    events.write_text(json.dumps([[i, "step", 270, 1] for i in range(12, frames, 30)]))
    run(
        PY,
        "engines/audio/scripts/arcade.py",
        "moonfall",
        "--events",
        events,
        "--out",
        dest / "score",
    )
    run(
        PY,
        ENGINE / "capture.py",
        game,
        "--godot",
        exe,
        "--size",
        "540x960",
        "--scale",
        "2",
        "--fps",
        "60",
        "--frames",
        str(frames),
        "--audio",
        dest / "score/mix.wav",
        "--out",
        dest / "check.mp4",
    )
    # A correctly sized file can still contain a frozen frame or silent track.
    media = ["ffmpeg", "-v", "error", "-i", str(dest / "check.mp4")]
    frames_rgb = subprocess.check_output(
        media
        + [
            "-vf",
            "fps=5,scale=54:96",
            "-frames:v",
            "4",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    size = 54 * 96 * 3
    if len(frames_rgb) != 4 * size or not any(
        abs(a - b) > 24 for a, b in zip(frames_rgb, frames_rgb[size:])
    ):
        raise SystemExit("No visible movement in the decoded walk")
    audio = subprocess.check_output(
        media + ["-t", "1", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    )
    if max(map(abs, array.array("h", audio)), default=0) < 128:
        raise SystemExit("The decoded soundtrack is silent")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--install", action="store_true", help="Create or update .cache/sprites"
    )
    parser.add_argument(
        "--video",
        action="store_true",
        help="Require Godot, FFmpeg and FFprobe and record two seconds",
    )
    parser.add_argument(
        "--full", action="store_true", help="Run the video check for 30 seconds"
    )
    parser.add_argument("--godot", default=os.environ.get("ASSETFORGE_GODOT"))
    parser.add_argument(
        "--arcade",
        action="store_true",
        help="Build and test all four Godot games headlessly",
    )
    parser.add_argument(
        "--portable",
        action="store_true",
        help="Use the local Windows binaries installed by video_tools.py",
    )
    args = parser.parse_args()
    if args.portable:
        import video_tools

        for _, _, names in video_tools.PACKAGES:
            for name in names:
                if not (video_tools.BIN / name).is_file():
                    parser.error(f"Missing {name}. Run tools/video_tools.py first.")
        args.godot = str(video_tools.BIN / video_tools.GODOT)
        os.environ["PATH"] = (
            str(video_tools.BIN) + os.pathsep + os.environ.get("PATH", "")
        )
    video = args.video or args.full or (args.portable and not args.arcade)
    media = video or args.arcade
    exe = check_video_tools(args.godot, video) if media else None
    client(media, args.install)
    run(PY, "-m", "unittest", "discover", "-s", ENGINE / "tests", "-v")
    if media:
        run(
            PY,
            "-m",
            "unittest",
            "discover",
            "-s",
            "engines/audio/tests",
            "-p",
            "test_production_audio.py",
            "-v",
        )
    output = ROOT / "out"
    output.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="quickstart-", dir=output))
    print("Output", dest, flush=True)
    run(
        PY,
        ENGINE / "sheets.py",
        "pack",
        "docs/images/animation/input",
        "--key",
        "magenta",
        "--parts",
        "largest",
        "--loop",
        "--colors",
        "24",
        "--out",
        dest / "walk",
    )
    if args.arcade:
        run(
            PY,
            "demos/arcade/build.py",
            "--out",
            dest / "arcade",
            "--test",
            "--godot",
            exe,
        )
    if video:
        replay(dest, exe, 1800 if args.full else 120)
    print(
        "Verified",
        "sprite, score and Godot video" if video else "CPU sprite packing",
        "and four playable projects" if args.arcade else "",
        "(no AI weights downloaded)",
        flush=True,
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
