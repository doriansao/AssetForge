"""Review packed sprite motion, edit frame events, and measure planted-foot drift."""

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

KINDS = (
    "foot_left",
    "foot_right",
    "landing",
    "impact",
    "active",
    "recovery",
    "sound",
    "socket",
    "blade_base",
    "blade_tip",
)


def load_sheet(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    file = path.parent / data["image"]
    if file.resolve().parent != path.parent.resolve():
        raise ValueError("Expected local atlas")
    frames = []
    with Image.open(file) as image:
        image = image.convert("RGBA")
        for record in data["frames"]:
            x, y, w, h = record["rect"]
            if (
                min(x, y) < 0
                or [w, h] != data["cell"]
                or min(w, h) < 1
                or x + w > image.width
                or y + h > image.height
            ):
                raise ValueError("Invalid frame rectangle")
            frames.append(image.crop((x, y, x + w, y + h)))
    if (
        not frames
        or len(frames) != data["frameCount"]
        or not 0 < float(data["fps"]) < math.inf
    ):
        raise ValueError("Invalid timing")
    return data, frames


def validate(track, data):
    if not isinstance(track, dict) or set(track) != {"stride", "events"}:
        raise ValueError("Expected stride and events")
    stride = track["stride"]
    if type(stride) not in (int, float) or not math.isfinite(stride) or stride < 0:
        raise ValueError("Stride must be finite and nonnegative")
    if not isinstance(track["events"], list):
        raise TypeError("Expected an event list")
    for e in track["events"]:
        if not isinstance(e, dict) or set(e) != {"kind", "frame", "end", "x", "y"}:
            raise ValueError("Expected kind, frame, end, x, y")
        if e["kind"] not in KINDS or any(
            type(e[k]) is not int for k in ("frame", "end", "x", "y")
        ):
            raise ValueError("Invalid event type or integer fields")
        if not 0 <= e["frame"] <= e["end"] < data["frameCount"]:
            raise ValueError("Invalid event interval")
        if not (0 <= e["x"] < data["cell"][0] and 0 <= e["y"] < data["cell"][1]):
            raise ValueError("Event outside cell")
    return track


def read_track(file, data):
    return validate(json.loads(file.read_text(encoding="utf-8-sig")), data)


class BladeError(ValueError):
    def __init__(self, frame, message):
        self.frame = frame
        super().__init__(f"{message} at frame {frame}")


def blade_samples(track):
    """Compile inclusive cell markers into paired, frame-indexed blade endpoints."""
    samples = {}
    for event in track["events"]:
        kind = event["kind"]
        if kind not in ("blade_base", "blade_tip"):
            continue
        for i in range(event["frame"], event["end"] + 1):
            pair = samples.setdefault(i, {})
            if kind in pair:
                raise BladeError(i, f"Duplicate {kind}")
            pair[kind] = [event["x"], event["y"]]
    for i, pair in samples.items():
        if len(pair) != 2:
            raise BladeError(i, "Mark both blade_base and blade_tip")
        if pair["blade_tip"] == pair["blade_base"]:
            raise BladeError(i, "Zero-length blade")
        if i - 1 not in samples and i + 1 not in samples:
            raise BladeError(i, "Blade trails need two consecutive marked frames")
    if not samples:
        raise ValueError("Blade trails need blade_base and blade_tip markers")
    return {
        str(i): pair["blade_tip"] + pair["blade_base"]
        for i, pair in sorted(samples.items())
    }


def save_track(path, track, data):
    validate(track, data)
    with path.open("x", encoding="utf8") as f:
        json.dump(track, f, indent=2, allow_nan=False)


def ground(mask):
    # Split the lowest strip into horizontal runs and return boot centers.
    rows = np.where(mask.any(axis=1))[0]
    if not len(rows):
        return []
    y = int(rows[-1])
    cols = np.where(mask[max(0, y - max(1, len(rows) // 25)) : y + 1].any(axis=0))[0]
    groups = np.split(cols, np.where(np.diff(cols) > 2)[0] + 1)
    return [round(float(c.mean())) for c in groups if len(c)]


def gait_curve(stride, offsets, contacts, masks):
    """Move pose changes to measured distances, keeping the stride periodic."""
    count = len(offsets)
    step = stride / count
    phase = np.asarray(offsets, dtype=float).copy()
    # Limit the change in phase per interval, including the wrap. This keeps
    # distinct poses in order even when the two boots momentarily merge.
    if step:
        limit = step * 0.60
        for _ in range(count):
            excess = np.roll(phase, -1) - phase
            overflow = excess - np.clip(excess, -limit, limit)
            if np.max(np.abs(overflow)) < 1e-6:
                break
            phase += (overflow - np.roll(overflow, 1)) * 0.25
        # Enforce the bound even for very short clips or extreme outliers.
        largest = np.max(np.abs(np.roll(phase, -1) - phase))
        if largest > limit:
            phase *= limit / largest
    else:
        phase.fill(0)
    bottoms = [
        int(rows[-1]) + 1 if len(rows := np.where(m.any(axis=1))[0]) else 0
        for m in masks
    ]
    baseline = max((bottoms[i] for i in contacts), default=0)
    return {
        "stride": stride,
        "distance": (np.arange(count) * step + phase).tolist(),
        "x": (np.asarray(offsets) - phase).tolist(),
        "y": [
            baseline - b if i in contacts and b else 0 for i, b in enumerate(bottoms)
        ],
        "planted": [i in contacts for i in range(count)],
    }


def analyze(data, frames, track, require_socket=False):
    validate(track, data)
    previous = None
    masks = []
    hist = []
    diffs = []
    warnings = []

    def flag(i, kind, value):
        warnings.append({"frame": i, "kind": kind, "value": round(float(value), 3)})

    for i, frame in enumerate(frames):
        rgba = np.asarray(frame)
        mask = rgba[:, :, 3] >= 96
        masks.append(mask)
        pixels = rgba[mask, :3]
        if not len(pixels):
            flag(i, "empty", 0)
        hsv = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_RGB2HSV)
        bins = np.where(
            (hsv[:, :, 1] < 45) | (hsv[:, :, 2] < 45), 12, hsv[:, :, 0] // 15
        )
        hist.append(np.bincount(bins[mask], minlength=13) / max(1, len(pixels)))
        if previous is not None:
            change = np.abs(rgba.astype(float) - previous).mean(axis=2)
            region = mask | masks[i - 1]
            diffs.append(float(change[region].mean()) if region.any() else 0)
        previous = rgba
    areas = np.array([m.sum() for m in masks])
    typical = max(1, float(np.median(areas)))
    palette = np.median(hist, axis=0)
    for i, m in enumerate(masks):
        drift = np.abs(hist[i] - palette).sum() / 2
        if drift > 0.16:
            flag(i, "palette_drift", drift)
        if areas[i] < 0.80 * typical:
            flag(i, "possible_limb_loss", areas[i] / typical)
        elif 0 < i < len(masks) - 1:
            missing = (masks[i - 1] & masks[i + 1] & ~m).sum() / typical
            if missing > 0.09:
                flag(i, "silhouette_dropout", missing)
    for i in range(2, len(diffs)):
        if max(diffs[i - 2 : i + 1]) < 2.0 and (i == 2 or diffs[i - 3] >= 2.0):
            flag(i - 2, "frozen", max(diffs[i - 2 : i + 1]))
    if diffs and np.median(diffs) > 0:
        for i, v in enumerate(diffs):
            if v > 3 * np.median(diffs):
                flag(i + 1, "motion_spike", v)
    if require_socket:
        covered = np.zeros(len(frames), dtype=bool)
        for marker in track["events"]:
            if marker["kind"] == "socket":
                covered[marker["frame"] : marker["end"] + 1] = True
        for i, present in enumerate(covered):
            if not present:
                flag(i, "missing_socket", 1)
    if any(e["kind"].startswith("blade_") for e in track["events"]):
        try:
            blade_samples(track)
        except BladeError as exc:
            warnings.append(
                {"frame": exc.frame, "kind": "invalid_blade", "value": str(exc)}
            )
    locks = []
    speed = track["stride"] / len(frames)
    for e in track["events"]:
        if not e["kind"].startswith("foot_"):
            continue
        x = e["x"]
        anchor = None
        offsets = []
        for i in range(e["frame"], e["end"] + 1):
            toes = ground(masks[i])
            if not toes:
                flag(i, "lost_contact", 1)
                break
            x = min(toes, key=lambda a: abs(a - x))
            world = x + speed * (i - e["frame"])
            if anchor is None:
                anchor = world
            offsets.append(round(anchor - world, 3))
            x -= speed
        peak = max(map(abs, offsets), default=0)
        if peak > max(2, data["cell"][0] * 0.015):
            flag(e["frame"], "foot_slide_px", peak)
        locks.append({"kind": e["kind"], "frame": e["frame"], "offsets": offsets})
    # Center each stance correction to avoid shifting the whole character.
    # Bridge unmarked flight frames and cross-fade the wrap of looping clips.
    samples = {}
    for lock in locks:
        values = lock["offsets"]
        if values:
            center = (max(values) + min(values)) / 2
            for j, v in enumerate(values):
                samples.setdefault(lock["frame"] + j, []).append(v - center)
    keys = sorted(samples)
    corrections = [0.0] * len(frames)
    if keys:
        corrections = (
            np.interp(
                np.arange(len(frames)),
                keys,
                [np.mean(samples[i]) for i in keys],
                period=len(frames) if data.get("loop") else None,
                left=0,
                right=0,
            )
            .round(3)
            .tolist()
        )
    return {
        "warnings": warnings,
        "locks": locks,
        "offsetX": corrections,
        "gait": gait_curve(track["stride"], corrections, samples, masks),
        "meanChange": round(float(np.mean(diffs)), 3) if diffs else 0,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sheet", type=Path)
    p.add_argument("--track", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--edit", action="store_true")
    p.add_argument(
        "--require-socket",
        action="store_true",
        help="Flag frames with no attachment event during headless review",
    )
    a = p.parse_args()
    data, frames = load_sheet(a.sheet)
    track = read_track(a.track, data) if a.track else {"stride": 0, "events": []}
    if a.edit:
        if a.require_socket:
            p.error("--require-socket is for headless review")
        if __package__:
            from .contact_editor import edit
        else:
            from contact_editor import edit

        edit(data, frames, track, a.out)
    else:
        report = analyze(data, frames, track, a.require_socket)
        with a.out.open("x") as f:
            json.dump(report, f, indent=2)
        print(len(report["warnings"]), "review flags")


if __name__ == "__main__":
    main()
