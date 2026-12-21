"""Seeded 160 BPM shooter score and sound kit used by the arcade replay."""

import audio_processor as af
import numpy as np


def synthesize(out):
    R = 44100
    beat = 60 / 160
    rng = np.random.default_rng(298)

    def clock(length):
        return np.arange(round(length * R)) / R

    def osc(hz, t):
        return np.sin(2 * np.pi * hz * t)

    def noise(t):
        return rng.normal(size=len(t))

    def filt(x, n):
        return np.convolve(x, np.ones(n) / n, "same")

    def save(key, a):
        a = af.normalise(af.fade(a, R, in_ms=1, out_ms=12), peak_db=-1.2)
        af.save(a, R, out / (key + ".wav"))

    def pitch(n):
        return 440 * 2 ** ((n - 69) / 12)

    def sound(note, dur, mode):
        t = clock(dur)
        f = pitch(note)
        if mode == "lead":
            phase = f * t + 0.034 * osc(6, t)
            x = (
                osc(1, phase)
                + 0.35 * osc(2.005, phase)
                + 0.31 * osc(3, phase)
                + 0.18 * osc(4, phase)
                + 0.09 * osc(7, phase)
            )
            x *= 0.56 + 0.44 * np.exp(-t * 12)
        elif mode == "arp":
            x = (osc(f, t) + 0.4 * osc(f * 2, t) + 0.1 * osc(f * 4, t)) * np.exp(
                -t * 19
            )
        elif mode == "bass":
            x = np.tanh(
                1.5 * osc(f, t)
                + 0.53 * osc(f * 2, t)
                + 0.33 * osc(f * 3, t)
                + 0.25 * osc(f * 4, t)
            )
        else:
            x = (
                sum(osc(f * k, t) / k for k in range(1, 7)) * 0.55
                + osc(f * 1.007, t) * 0.38
            )
            x *= 0.7 - 0.3 * osc(1 / beat, t + 0.07)
        return x * np.minimum(1, t * 180) * np.minimum(1, (dur - t) * 38)

    t = clock(0.33)
    kick = np.sin(2 * np.pi * (51 * t - 3 * np.exp(-45 * t))) * np.exp(
        -t * 10
    ) + 0.12 * noise(t) * np.exp(-t * 210)
    snare = osc(183, t) * 0.7 * np.exp(-24 * t) + (
        noise(t) * 0.24 + filt(noise(t), 6) * 0.8
    ) * np.exp(-16 * t)
    h = noise(t)
    hat = (h - filt(h, 9)) * np.exp(-t * 54)
    theme = np.zeros(R * 22)

    def put(pos, clip, level):
        i = round(pos * beat * R)
        n = min(len(clip), len(theme) - i)
        if n > 0:
            theme[i : i + n] += clip[:n] * level

    chords = [(38, 53, 57, 60), (34, 50, 53, 57), (36, 52, 55, 60), (33, 49, 52, 55)]
    melody = [
        [74, 77, 81, 84, 81, 79],
        [77, 74, 70, 74, 77, 81],
        [79, 76, 72, 76, 79, 82],
        [81, 76, 73, 76, 81, 85],
        [86, 81, 77, 81, 84, 86],
        [82, 77, 74, 77, 81, 82],
        [84, 79, 76, 79, 82, 84],
        [81, 85, 88, 85, 81, 76],
    ]
    for bar in range(14):
        base = bar * 4
        bass, *notes = chords[bar % 4]
        for note in notes:
            put(base, sound(note, beat * 3.87, "pad"), 0.103)
        for j in range(8):
            pos = base + j * 0.5
            put(
                pos,
                sound(bass + (12 if j in [3, 6] else 0), beat * 0.42, "bass"),
                0.325,
            )
            put(pos, hat, 0.045 if j % 2 else 0.028)
            if j in [0, 4, 7]:
                put(pos, kick, 0.66)
            if j in [2, 6]:
                put(pos, snare, 0.64)
        for j in range(16):
            put(
                base + j * 0.25,
                sound(notes[[0, 1, 2, 1][j % 4]] + 12, 0.133, "arp"),
                0.16,
            )
        for k, (p, l) in enumerate(
            [(0, 0.7), (0.75, 0.23), (1, 0.89), (2, 0.46), (2.5, 0.43), (3, 0.95)]
        ):
            note = melody[bar % 8][k]
            clip = sound(note, beat * l, "lead")
            put(base + p, clip, 0.235)
            put(base + p + 0.75, clip, 0.066)
        if bar % 4 == 3:
            for j in range(4):
                put(base + 3 + j * 0.25, snare, 0.19 + j * 0.055)
    save("theme", np.tanh(theme * 1.24))
    t = clock(0.3)
    save("shot", np.sin(2 * np.pi * (280 * t - 32 * np.exp(-37 * t))) * np.exp(-30 * t))
    t = clock(1.65)
    save(
        "blast",
        (filt(noise(t), 105) * 4.6 + filt(noise(t), 19) * 0.82 + 0.45 * osc(44, t))
        * np.exp(-4.9 * t)
        + noise(t) * 0.2 * np.exp(-19 * t),
    )
    save(
        "cannon",
        np.sin(2 * np.pi * (49 * t - 5 * np.exp(-31 * t))) * np.exp(-9 * t)
        + filt(noise(t), 23) * 1.5 * np.exp(-7 * t),
    )
    chime = np.zeros(len(t))
    for i, n in enumerate([74, 78, 81, 86, 90]):
        x = sound(n, 0.46, "arp")
        k = round(R * 0.073 * i)
        chime[k : k + len(x)] += x
    save("pickup", chime)
    t = clock(2.6)
    save("alert", osc(1, 550 * t - 8 * osc(2.67, t)) * np.clip(2 * osc(2.67, t), 0, 1))
    t = clock(3)
    save(
        "jet",
        (
            filt(noise(t), 35) * 1.75
            + filt(noise(t), 140) * 4
            + 0.1 * osc(1, 215 * t - 27 * t * t)
        )
        * np.exp(-(((t - 0.57) / 0.64) ** 2)),
    )
