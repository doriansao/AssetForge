"""Capture a Godot 4 project straight into FFmpeg with a fixed simulation clock."""

import argparse
import json
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path


def check_video(path, n, fps, width, height, sound):
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    if (int(video["nb_frames"]), video["width"], video["height"]) != (
        n,
        width,
        height,
    ) or abs(float(video["duration"]) - n / fps) > 0.001:
        raise RuntimeError("Video failed frame, size or duration check")
    if sound and not any(
        s["codec_type"] == "audio" and abs(float(s["duration"]) - n / fps) < 0.03
        for s in info["streams"]
    ):
        raise RuntimeError("Audio duration mismatch")


def capture(a):
    start = time.perf_counter()
    out = a.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    # Keep failed encodes out of the delivery directory. Link only after
    # validation, without replacing a file created by a concurrent capture.
    with tempfile.TemporaryDirectory(dir=out.parent) as staging:
        movie = Path(staging) / out.name
        _record(a, movie, out.with_suffix(".godot.log"))
        out.hardlink_to(movie)
    elapsed = time.perf_counter() - start
    print(
        json.dumps({"seconds": elapsed, "frames": a.frames, "fps": a.frames / elapsed})
    )


def _record(a, out, log):
    start = time.perf_counter()
    w, h = map(int, a.size.split("x"))
    if (
        min(w, h, a.frames, a.scale, a.fps) <= 0
        or (w * a.scale) % 2
        or (h * a.scale) % 2
    ):
        raise ValueError("Expected positive parameters and even output dimensions")
    if not (a.project / "project.godot").is_file():
        raise ValueError("Missing project.godot")
    ff = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        a.size,
        "-framerate",
        str(a.fps),
        "-i",
        "pipe:0",
    ]
    if a.audio:
        ff += ["-i", a.audio, "-af", "apad", "-c:a", "aac", "-b:a", "256k"]
    ff += [
        "-t",
        str(a.frames / a.fps),
        "-vf",
        f"scale=iw*{a.scale}:ih*{a.scale}:flags=neighbor:out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-preset",
        "veryfast",
        "-movflags",
        "+faststart",
        out,
    ]
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        server.settimeout(1)
        cmd = [
            a.godot,
            "--log-file",
            log,
            "--path",
            a.project.resolve(),
            "--script",
            Path(__file__).with_suffix(".gd").resolve(),
            "--audio-driver",
            "Dummy",
            "--disable-vsync",
            "--fixed-fps",
            str(a.fps),
            "--",
            "assetforge-capture",
            str(server.getsockname()[1]),
            str(a.frames),
            str(w),
            str(h),
        ]
        with subprocess.Popen(
            cmd, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        ) as game:
            try:
                while True:
                    try:
                        conn, _ = server.accept()
                        break
                    except TimeoutError:
                        if game.poll() is not None or time.perf_counter() - start > 90:
                            raise RuntimeError("Godot failed to connect")
                with conn, subprocess.Popen(ff, stdin=subprocess.PIPE) as encoder:
                    conn.settimeout(60)
                    total = 0
                    while True:
                        data = conn.recv(1024 * 1024)
                        if not data:
                            break
                        total += len(data)
                        if total > w * h * 3 * a.frames:
                            raise RuntimeError("Viewport larger than requested")
                        encoder.stdin.write(data)
                    encoder.stdin.close()
                    if encoder.wait() or total != w * h * 3 * a.frames:
                        raise RuntimeError(
                            f"Capture failed, got {total} bytes. Check viewport size."
                        )
                if game.wait(timeout=30):
                    raise RuntimeError("Godot error")
            finally:
                if game.poll() is None:
                    game.kill()
    if log.exists() and "ERROR:" in log.read_text(errors="replace"):
        raise RuntimeError(f"Godot reported errors. See {log}")
    check_video(out, a.frames, a.fps, w * a.scale, h * a.scale, a.audio)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--godot", default=os.environ.get("ASSETFORGE_GODOT") or "godot")
    p.add_argument("--size", required=True, help="native viewport WIDTHxHEIGHT")
    p.add_argument("--scale", type=int, default=1)
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--audio", type=Path)
    p.add_argument("--out", type=Path, required=True)
    capture(p.parse_args())
