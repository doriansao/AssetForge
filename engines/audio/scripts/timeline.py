"""Beat-grid score editor and sample-aligned renderer for AssetForge WAVs."""

import argparse
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

RATE = 44100


def seconds(clip, bpm):
    if "beat" in clip:
        return float(clip["beat"]) * 60 / bpm
    return float(clip["start"])


def beats(doc):
    bpm = float(doc["bpm"])
    if not 0 < bpm <= 600 or not 0 < doc["duration"] <= 3600:
        raise ValueError("Invalid duration or BPM")
    if doc.get("fps", 1) <= 0 or doc.get("width", 1) <= 0:
        raise ValueError("FPS and stage width must be positive")
    return np.arange(0, doc["duration"], 60 / bpm)


def cues(doc, base):
    result = []
    for frame, name, x, gain in json.loads((base / doc["events"]).read_text()):
        settings = doc["sounds"][name]
        pan = np.clip(x / doc["width"] * 2 - 1, -1, 1) * 0.54
        result.append(
            dict(
                **settings,
                start=frame / doc["fps"],
                pan=pan,
                velocity=gain,
                variation=1 + settings.get("vary", 0) * math.sin(frame * 0.812),
            )
        )
    return result


def tail_flags(data):
    """Flag low RMS and high spectral flatness in half-second blocks."""
    flags = []
    for i in range(0, len(data) - RATE // 2 + 1, RATE // 2):
        chunk = data[i : i + RATE // 2].mean(axis=1)
        power = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk)))) ** 2 + 1e-12
        if np.mean(chunk**2) < 1e-5:
            flags.append((i / RATE, "quiet"))
        elif np.exp(np.log(power).mean()) / power.mean() > 0.28:
            flags.append((i / RATE, "noise-like"))
    return flags


def render(doc, base):
    markers = beats(doc)
    n = round(doc["duration"] * RATE)
    mix = np.zeros((n, 2))
    cache = {}
    warnings = {}
    events = cues(doc, base) if doc.get("events") else []
    for clip in doc["clips"] + events:
        path = base / clip["file"]
        if path not in cache:
            source, rate = sf.read(path, always_2d=True)
            if rate != RATE or source.shape[1] > 2 or not np.isfinite(source).all():
                raise ValueError(f"Expected mono/stereo finite 44100 Hz WAV: {path}")
            cache[path] = source
            if "velocity" not in clip:
                warnings[clip["file"]] = tail_flags(source)
        source = cache[path]
        start = round(seconds(clip, doc["bpm"]) * RATE)
        offset = round(clip.get("offset", 0) * RATE)
        length = round(clip["length"] * RATE)
        pitch = clip.get("pitch", 1) * clip.get("variation", 1)
        if (
            start < 0
            or offset < 0
            or offset >= len(source)
            or length <= 0
            or pitch <= 0
        ):
            raise ValueError(f"Invalid clip position, length or pitch: {clip}")
        if start >= n:
            continue
        count = min(length, n - start, math.ceil((len(source) - offset) / pitch))
        index = np.arange(count) * pitch + offset
        if pitch == 1:
            audio = source[offset : offset + count]
        else:
            audio = np.column_stack(
                [np.interp(index, np.arange(len(source)), s) for s in source.T]
            )
        fade_in = clip.get("fade_in", 0.002)
        fade_out = clip.get("fade_out", 0.025)
        if min(fade_in, fade_out) < 0:
            raise ValueError("Negative fade")
        ramp = np.arange(count)
        env = (
            np.minimum(1, ramp / max(1, fade_in * RATE)) if fade_in else np.ones(count)
        )
        if fade_out:
            env *= np.minimum(1, ramp[::-1] / max(1, fade_out * RATE))
        pan = np.clip(clip.get("pan", 0), -1, 1)
        gain = clip.get("gain", 1) * clip.get("velocity", 1)
        mix[start : start + count] += (
            audio * env[:, None] * gain * np.sqrt([1 - pan, 1 + pan])
        )
    if not np.isfinite(mix).all():
        raise ValueError("Non-finite mix")
    mix = 0.76 * np.tanh(mix * doc.get("master", 1.4))
    fade = min(n, round(RATE * 0.16))
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return mix, {
        "samples": n,
        "cues": len(events),
        "beats": markers.tolist(),
        "source_flags": warnings,
    }


def export(doc, base, out):
    audio, meta = render(doc, base)
    if out.exists() or out.with_suffix(".markers.json").exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, audio, RATE, subtype="PCM_16")
    out.with_suffix(".markers.json").write_text(json.dumps(meta, indent=2))
    print(out, len(audio), "samples", meta["cues"], "cues", len(meta["beats"]), "beats")


def edit(doc, path):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("AssetForge  /  Score timeline")
    root.geometry("1060x530")
    form = ttk.Frame(root, padding=12)
    form.pack(fill="both", expand=True)
    status = tk.StringVar()
    top = ttk.Frame(form)
    top.pack(fill="x")
    params = {}
    for key in ("duration", "bpm", "fps"):
        ttk.Label(top, text=key.upper()).pack(side="left", padx=6)
        params[key] = tk.StringVar(value=doc[key])
        ttk.Entry(top, width=8, textvariable=params[key]).pack(side="left")
    canvas = tk.Canvas(form, bg="#101d31", height=190, highlightthickness=0)
    canvas.pack(fill="x", pady=12)
    columns = (
        "file",
        "beat",
        "start",
        "offset",
        "length",
        "gain",
        "fade_in",
        "fade_out",
    )
    table = ttk.Treeview(form, columns=columns, show="headings", height=6)
    for k in columns:
        table.heading(k, text=k.upper())
        table.column(k, width=270 if k == "file" else 92)
    table.pack(fill="x")

    def redraw(*_):
        table.delete(*table.get_children())
        canvas.delete("all")
        scale = max(1, canvas.winfo_width() - 24) / doc["duration"]
        for i, sec in enumerate(beats(doc)):
            x = 12 + sec * scale
            canvas.create_line(
                x, 24, x, 176, fill="#597287" if i % 4 == 0 else "#223851"
            )
            if i % 4 == 0:
                canvas.create_text(x, 13, text=str(i), fill="#bccfe3")
        for i, c in enumerate(doc["clips"]):
            table.insert("", "end", iid=str(i), values=[c.get(k, "") for k in columns])
            x = 12 + seconds(c, doc["bpm"]) * scale
            y = 30 + 26 * (i % 4)
            canvas.create_rectangle(
                x, y, x + c["length"] * scale, y + 23, fill="#49d8c6"
            )
            canvas.create_text(x + 5, y + 11, anchor="w", text=Path(c["file"]).stem)
        events = cues(doc, path.parent) if doc.get("events") else []
        for c in events:
            x = 12 + c["start"] * scale
            canvas.create_line(
                x, 175, x, 175 - 27 * c.get("gain", 1), fill="#ffd15e", width=2
            )
        status.set(
            f"{len(events)} synced cues in gold   •   Double-click a cell to edit. Enter a beat or a start time in seconds."
        )

    def change(event):
        from tkinter.simpledialog import askstring

        row = table.identify_row(event.y)
        if not row:
            return
        key = columns[int(table.identify_column(event.x)[1:]) - 1]
        clip = doc["clips"][int(row)]
        val = askstring("Edit clip", key, initialvalue=str(clip.get(key, "")))
        if val is None:
            return
        try:
            clip[key] = val if key == "file" else float(val)
            if key in ("beat", "start"):
                clip.pop("beat" if key == "start" else "start", None)
            redraw()
        except ValueError as exc:
            messagebox.showerror("Invalid value", str(exc))

    previews = tempfile.TemporaryDirectory()

    def act(action):

        try:
            updated = dict(doc, **{k: float(v.get()) for k, v in params.items()})
            beats(updated)
            doc.update(updated)
            if action == "Add WAV":
                src = filedialog.askopenfilename(filetypes=[("WAV", "*.wav")])
                if src:
                    doc["clips"].append(
                        {
                            "file": os.path.relpath(src, path.parent),
                            "beat": 0,
                            "length": sf.info(src).duration,
                            "gain": 1,
                        }
                    )
            if action == "Remove" and table.selection():
                doc["clips"].pop(int(table.selection()[0]))
            if action == "Save":
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(doc, indent=2))
            if action in ("Play", "Stop"):
                import winsound

                winsound.PlaySound(None, 0)
                if action == "Play":
                    audio, _ = render(doc, path.parent)
                    tmp = Path(previews.name) / "preview.wav"
                    sf.write(tmp, audio, RATE, subtype="PCM_16")
                    winsound.PlaySound(
                        str(tmp), winsound.SND_FILENAME | winsound.SND_ASYNC
                    )
            if action == "Render WAV":
                dst = filedialog.asksaveasfilename(defaultextension=".wav")
                if dst:
                    export(doc, path.parent, Path(dst))
            redraw()
        except (
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
        ) as exc:
            messagebox.showerror("Timeline", str(exc))

    table.bind("<Double-1>", change)
    canvas.bind("<Configure>", redraw)
    ttk.Label(form, textvariable=status).pack(pady=9)
    buttons = ["Apply grid", "Add WAV", "Remove", "Save", "Render WAV"]
    if os.name == "nt":
        buttons += ["Play", "Stop"]
    for name in buttons:
        ttk.Button(form, text=name, command=lambda n=name: act(n)).pack(
            side="left", padx=3
        )
    redraw()
    root.mainloop()
    if os.name == "nt":
        import winsound

        winsound.PlaySound(None, 0)
    previews.cleanup()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    actions = p.add_mutually_exclusive_group(required=True)
    actions.add_argument("--edit", action="store_true")
    actions.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.edit and not a.project.exists():
        doc = {"duration": 30, "fps": 60, "bpm": 120, "clips": []}
    else:
        doc = json.loads(a.project.read_text())
    if a.edit:
        edit(doc, a.project)
    else:
        export(doc, a.project.parent, a.out)
