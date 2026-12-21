"""Optional portable Windows x64 tools. No machine-wide install or PATH edits."""

import hashlib
import os
import platform
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / ".cache/video-tools"
GODOT = "Godot_v4.7.2-stable_win64_console.exe"
# Windows x64 installer hashes from microsoft/winget-pkgs, GodotEngine.GodotEngine
# 4.7.2 and Gyan.FFmpeg 9.0.2. Only unpack the named standalone binaries.
PACKAGES = [
    (
        "https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_win64.exe.zip",
        "731980f9608d61333e5baf54a2ef17210acc7a538446c0cb9969f002aca1e953",
        [GODOT, GODOT.replace("_console", "")],
    ),
    (
        "https://github.com/GyanD/codexffmpeg/releases/download/9.0.2/ffmpeg-9.0.2-full_build.zip",
        "759d0a9831c436a0eb331ad36f236c06cb04aaa0005da46571f0e9d3d9206f6b",
        ["ffmpeg.exe", "ffprobe.exe"],
    ),
]


def install():
    if os.name != "nt" or platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("Portable downloads support Windows x64 only.")
    BIN.parent.mkdir(exist_ok=True)
    if BIN.exists():
        raise SystemExit(f"Preserving {BIN}. Use quickstart.py --portable to test it.")
    with tempfile.TemporaryDirectory(dir=BIN.parent) as work:
        stage = Path(work) / "bin"
        stage.mkdir()
        for url, expected, names in PACKAGES:
            print("Downloading", url, flush=True)
            archive = Path(work) / "download.zip"
            with (
                urllib.request.urlopen(url, timeout=90) as response,
                archive.open("wb") as out,
            ):
                shutil.copyfileobj(response, out)
            with archive.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != expected:
                    raise SystemExit(f"Checksum mismatch for {url}")
            with zipfile.ZipFile(archive) as files:
                for name in names:
                    (member,) = [m for m in files.namelist() if Path(m).name == name]
                    with files.open(member) as src, (stage / name).open("xb") as dst:
                        shutil.copyfileobj(src, dst)
        stage.rename(BIN)
    print("Installed verified video tools in", BIN)


if __name__ == "__main__":
    install()
