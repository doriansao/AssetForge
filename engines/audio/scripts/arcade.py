"""Recreate the 30-second arcade arrangements and effect kits without model weights."""

import argparse
import json
import math
from pathlib import Path

import audio_processor as af
import breakwater
import numpy as np
import timeline

PRESETS = {
    "moonfall": ("Vesper", 96),
    "voltage": ("Voltage", 144),
    "reef": ("Reef", 112),
}
SOUNDS = frozenset(
    [
        "select",
        "pop",
        "drop",
        "swap",
        "jump",
        "bubble",
        "gem",
        "win",
        "chain",
        "unlock",
        "bonus",
        "swish",
        "blade",
        "dash",
        "roar",
        "land",
        "step",
        "punch",
        "kick",
        "shatter",
        "heavy",
        "hurt",
        "burst",
        "block",
    ]
)
R = timeline.RATE
pi = np.pi


def generate(preset, events, folder):
    """Write the editable sources, timeline, markers and stereo mix to a new folder."""
    shooter = preset == "breakwater"
    if shooter:
        doc = json.loads(Path(__file__).with_name("breakwater.json").read_text())
    valid = doc["sounds"] if shooter else SOUNDS
    for frame, key, x, gain in events:
        if key not in valid or not isinstance(frame, int) or not 0 <= frame < 1800:
            raise ValueError(f"Invalid cue at frame {frame}: {key}")
        if not math.isfinite(x) or not math.isfinite(gain) or gain < 0:
            raise ValueError(f"Invalid cue position or gain at frame {frame}")
    folder.mkdir(parents=True, exist_ok=False)
    out = folder / "audio"
    (folder / "events.json").write_text(json.dumps(events))
    if shooter:
        breakwater.synthesize(out)
    else:
        doc = arrange(preset, events, out)
    (folder / "score.json").write_text(json.dumps(doc, indent=2))
    timeline.export(doc, folder, folder / "mix.wav")


def arrange(preset, events, out):
    name, bpm = PRESETS[preset]
    rng = np.random.default_rng(406 + len(name))
    beat = 60 / bpm

    def time(d):
        return np.arange(round(R * d)) / R

    def sin(f, t):
        return np.sin(2 * pi * f * t)

    def freq(note):
        return 440 * 2 ** ((note - 69) / 12)

    def rand(t):
        return rng.normal(size=len(t))

    def lp(x, n):
        return np.convolve(x, np.ones(n) / n, "same")

    def sweep(t, a, b, decay):
        return np.sin(2 * pi * (b * t + (a - b) * decay * (1 - np.exp(-t / decay))))

    def inst(t, m, kind):
        f = freq(m)
        if kind == "bell":
            x = (
                sin(f, t)
                + 0.41 * sin(2.008 * f, t) * np.exp(-t * 7)
                + 0.25 * sin(3.96 * f, t) * np.exp(-10 * t)
            ) * np.exp(-t * 4.3)
        elif kind == "pad":
            x = (
                (
                    sin(f, t)
                    + 0.62 * sin(f * 1.005, t)
                    + 0.24 * sin(2 * f, t)
                    + 0.14 * sin(3 * f, t)
                )
                * np.minimum(1, t * 4)
                * 0.55
            )
        elif kind == "flute":
            x = (
                sin(1, f * t + 0.037 * sin(5, t))
                + 0.23 * sin(f * 2, t)
                + 0.1 * sin(f * 3, t)
            )
            x *= np.minimum(1, t * 19) * (0.8 + 0.18 * sin(5, t))
        elif kind == "pluck":
            x = (sin(f, t) + 0.5 * sin(2 * f, t) + 0.24 * sin(3 * f, t)) * np.exp(
                -6 * t
            )
        elif kind == "bass":
            x = np.tanh(
                1.6 * sin(f, t)
                + 0.7 * sin(2 * f, t)
                + 0.33 * sin(3 * f, t)
                + 0.28 * sin(4 * f, t)
            )
        elif kind == "brass":
            x = np.tanh(
                sum(sin(f * i, t) / i for i in range(1, 9)) * 1.55
            ) * 0.82 + 0.22 * sin(f * 1.006, t)
            x *= 0.65 + 0.35 * np.exp(-12 * t)
        elif kind == "kick":
            x = sweep(t, 184, 47, 0.024) * np.exp(-t * 11) + 0.11 * rand(t) * np.exp(
                -t * 270
            )
        elif kind == "snare":
            x = (
                0.68 * sin(190, t) * np.exp(-t * 13)
                + lp(rand(t), 4) * 0.71
                + 0.17 * rand(t)
            ) * np.exp(-t * 14)
        elif kind == "hat":
            h = rand(t)
            x = (h - lp(h, 8)) * np.exp(-47 * t)
        elif kind == "tom":
            x = (sweep(t, 152, 76, 0.09) + 0.14 * rand(t)) * np.exp(-8 * t)
        return x * np.minimum(1, t * 280) * np.minimum(1, (t[-1] - t) * 22)

    mix = np.zeros(30 * R)

    def play(pos, kind, note, dur, level):
        start = round(pos * beat * R)
        if start >= len(mix):
            return
        x = inst(time(dur * beat), note, kind)
        l = min(len(x), len(mix) - start)
        mix[start : start + l] += x[:l] * level

    if name == "Reef":
        chords = [
            (48, 64, 67, 71),
            (45, 60, 64, 67),
            (41, 57, 60, 64),
            (43, 59, 62, 65),
        ]
        melody = [
            [76, 79, 84, 83, 79],
            [81, 76, 72, 74, 76],
            [77, 81, 84, 88, 86],
            [83, 79, 74, 76, 79],
            [84, 83, 79, 76, 74],
            [72, 76, 79, 83, 81],
            [77, 79, 81, 84, 88],
            [86, 83, 79, 74, 71],
        ]
    elif name == "Vesper":
        chords = [
            (38, 53, 57, 64),
            (34, 50, 53, 57),
            (31, 50, 55, 58),
            (33, 49, 52, 57),
        ]
        melody = [
            [74, 81, 77, 76],
            [74, 70, 69, 65],
            [67, 74, 77, 79],
            [76, 73, 69, 73],
            [74, 81, 84, 86],
            [82, 81, 77, 74],
            [79, 74, 70, 67],
            [69, 73, 76, 81],
        ]
    else:
        chords = [
            (40, 55, 59, 62),
            (36, 52, 55, 59),
            (38, 54, 57, 60),
            (35, 51, 54, 59),
        ]
        melody = [
            [76, 79, 81, 83, 86, 83, 79],
            [84, 83, 79, 76, 72, 76, 79],
            [81, 78, 74, 76, 78, 81, 84],
            [83, 78, 75, 71, 75, 78, 83],
        ]
    for i in range(math.ceil(30 / beat / 4)):
        base = i * 4
        bass, *ch = chords[i % 4]
        lead = melody[i % len(melody)]
        if name == "Reef":
            for j in range(8):
                play(base + j * 0.5, "pluck", ch[[0, 1, 2, 1][j % 4]], 0.54, 0.17)
                play(base + j * 0.5, "hat", 1, 0.3, 0.019)
            for j in [0, 1.5, 2.5]:
                play(base + j, "pluck", bass, 0.9, 0.46)
            for j in [0, 2]:
                play(base + j, "kick", 1, 0.75, 0.27)
            for j in [1, 3]:
                play(base + j, "snare", 1, 0.45, 0.125)
            for j, n in enumerate(lead):
                b = base + [0, 0.75, 1.5, 2, 3][j]
                play(b, "bell", n, 1.25, 0.28)
                play(b + 0.33, "bell", n, 1, 0.053)
        if name == "Vesper":
            for n in ch:
                play(base, "pad", n, 4.5, 0.155)
            for j in range(8):
                play(base + j * 0.5, "bell", ch[[0, 1, 2, 1][j % 4]] + 12, 0.97, 0.115)
            play(base, "pad", bass, 4, 0.32)
            for j, n in enumerate(lead):
                b = base + [0, 1.5, 2, 3][j]
                play(b, "flute", n, [1.43, 0.47, 0.95, 0.93][j], 0.216)
                play(b + 0.48, "flute", n, 0.78, 0.06)
            for j in [0, 2.5] if i < 7 else [0, 0.75, 1.5, 2, 2.75, 3.5]:
                play(base + j, "tom", 0, 0.7, 0.37)
            if i >= 7:
                for j in range(8):
                    play(base + j * 0.5, "bass", bass, 0.4, 0.135)
        if name == "Voltage":
            for j in range(16):
                if j in (0, 2, 3, 6, 8, 10, 13, 14):
                    play(
                        base + j * 0.25,
                        "bass",
                        bass + (12 if j in [3, 10, 14] else 0),
                        0.39,
                        0.32,
                    )
                play(base + j * 0.25, "hat", 1, 0.22, 0.065 if j % 2 == 0 else 0.029)
            for j in [0, 1.5, 2, 2.75]:
                play(base + j, "kick", 0, 0.85, 0.78)
            for j in [1, 3]:
                play(base + j, "snare", 0, 0.77, 0.58)
            for j in [0.5, 1.75, 2.5, 3.5]:
                for n in ch:
                    play(base + j, "brass", n, 0.22, 0.125)
            for j, n in enumerate(lead):
                b = base + [0, 0.5, 0.75, 1.5, 2, 2.5, 3.25][j]
                play(
                    b,
                    "brass",
                    n - (12 if i % 8 >= 4 else 0),
                    [0.45, 0.23, 0.61, 0.43, 0.42, 0.69, 0.59][j],
                    0.213,
                )
                play(b + 0.75, "brass", n, 0.3, 0.055)
            if i % 4 == 3:
                for j in range(4):
                    play(base + 3 + j * 0.25, "snare", 0, 0.38, 0.12 + j * 0.065)

    def write(key, a):
        af.save(
            af.normalise(af.fade(a, R, in_ms=2, out_ms=14), peak_db=-1),
            R,
            out / (key + ".wav"),
        )

    def fx(key):
        t = time(1.6)
        h = rand(t)
        if key in ("select", "pop", "drop", "swap", "jump", "bubble"):
            a, b = {
                "select": (560, 930),
                "pop": (840, 265),
                "drop": (400, 140),
                "swap": (330, 1110),
                "jump": (210, 770),
                "bubble": (600, 1440),
            }[key]
            return sweep(t, a, b, 0.055) * np.exp(-t * (11 if key == "jump" else 22))
        if key in ["gem", "win", "chain", "unlock", "bonus"]:
            x = np.zeros_like(t)
            for j, n in enumerate(
                {
                    "gem": [81, 88],
                    "chain": [79, 83, 86, 91],
                    "win": [72, 76, 79, 84, 88, 91, 96],
                    "unlock": [62, 69, 77, 81, 86],
                    "bonus": [76, 79, 83, 88],
                }[key]
            ):
                k = round(R * j * (0.112 if key == "win" else 0.075))
                x[k:] += inst(t[: len(t) - k], n, "bell")
            return x
        if key in ["swish", "blade", "dash"]:
            x = lp(h, 12) - lp(h, 128)
            v = 0.086 if key == "swish" else 0.16
            return x * np.exp(-(((t - v * 0.52) / (v * 0.36)) ** 2)) + (
                0.21 * sweep(t, 1800, 380, 0.086) * np.exp(-t * 9)
                if key == "blade"
                else 0
            )
        if key == "roar":
            return (
                lp(h, 96) * 3 + sweep(t, 145, 36, 0.62) + 0.46 * sweep(t, 269, 44, 0.35)
            ) * np.exp(-t * 1.9)
        speed = {
            "land": 24,
            "step": 39,
            "punch": 22,
            "kick": 12,
            "shatter": 5,
            "heavy": 6,
            "hurt": 11,
            "burst": 9,
            "block": 22,
        }[key]
        x = lp(h, 24) * 2.4 + lp(h, 117) * 3.6 + 0.92 * sweep(t, 222, 53, 0.042)
        if key in ("kick", "punch", "shatter", "burst"):
            x += 0.55 * h * np.exp(-25 * t)
        if key in ("shatter", "block"):
            x += 0.33 * sin(1294, t) + 0.23 * sin(1841, t)
        return x * np.exp(-t * speed)

    write("theme", np.tanh(mix))
    doc = {
        "duration": 30,
        "fps": 60,
        "bpm": bpm,
        "width": 540,
        "events": "events.json",
        "master": 1.23,
        "clips": [
            {
                "file": "audio/theme.wav",
                "beat": 0,
                "length": 30,
                "gain": 0.86,
                "fade_out": 0.46,
            }
        ],
        "sounds": {},
    }
    for key in sorted({e[1] for e in events}):
        write(key, fx(key))
        gain = {
            "select": 0.19,
            "pop": 0.43,
            "step": 0.14,
            "drop": 0.17,
            "win": 0.64,
            "swap": 0.15,
            "chain": 0.5,
            "blade": 0.43,
            "jump": 0.25,
            "gem": 0.33,
            "punch": 0.67,
            "kick": 0.77,
            "roar": 0.48,
            "heavy": 0.83,
            "land": 0.29,
            "swish": 0.34,
            "dash": 0.38,
        }.get(key, 0.52)
        doc["sounds"][key] = {
            "file": "audio/" + key + ".wav",
            "length": 1.57,
            "gain": gain,
            "vary": 0.065 if key not in ("gem", "win", "unlock", "bonus") else 0,
        }
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", choices=[*PRESETS, "breakwater"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--events",
        type=Path,
        help="Optional JSON array of [frame, sound, x, gain] rows at 60 fps, 540px stage. Breakwater accepts jet, shot, alert, cannon, pickup, blast and hit. Other presets: "
        + ", ".join(sorted(SOUNDS)),
    )
    args = parser.parse_args()
    try:
        generate(
            args.preset,
            json.loads(args.events.read_text()) if args.events else [],
            args.out,
        )
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
