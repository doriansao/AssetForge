"""Deterministic PNG preparation, registration and sprite sheet export. CPU only."""

import argparse
import json
import re
from itertools import pairwise
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps


def size(text):
    w, h = map(int, text.lower().split("x"))
    if min(w, h) <= 0:
        raise ValueError("Expected positive WIDTHxHEIGHT")
    return w, h


def _despill_sample(rgba, rgb, matte):
    """Unmix green/magenta plate color only along the surviving silhouette."""
    mr, mg, mb = matte
    r, g, b = rgb.transpose(2, 0, 1)
    if min(mr, mb) - mg >= 64:
        strength = min(mr, mb) - mg
        chroma = np.minimum(r, b) - g
    elif mg - max(mr, mb) >= 64:
        strength = mg - max(mr, mb)
        chroma = g - np.maximum(r, b)
    else:
        return

    # The same boundary rule applies to enclosed holes. Preserve the local
    # foreground's own chroma instead of neutralizing purple or green fills.
    mask = (rgba[:, :, 3] > 0).astype(np.uint8)
    # A generated 512px plate can have several pixels of color bleed.
    radius = max(2, min(8, min(mask.shape) // 100))
    kernel = np.ones((2 * radius + 1,) * 2, np.uint8)
    core = cv2.erode(mask, kernel)
    if not core.any():
        # A thin glyph has no interior to estimate a foreground color from.
        return
    # A single noisy core pixel must not protect a whole patch of fringe.
    ink = cv2.dilate(np.where(core, cv2.medianBlur(chroma, 3), 0), kernel)
    ink = np.maximum(ink, 0)
    edge = (mask != core) & (ink < strength) & (chroma > ink + 4)
    if not edge.any():
        return
    # observed = coverage * foreground + (1 - coverage) * plate
    coverage = ((strength - chroma[edge]) / (strength - ink[edge])).clip(0, 1)
    a = coverage[:, None]
    color = (rgb[edge] - (1 - a) * matte) / np.maximum(a, 1 / 255)
    rgba[edge, :3] = np.rint(color).clip(0, 255).astype(np.uint8)
    rgba[edge, 3] = np.rint(rgba[edge, 3] * coverage).astype(np.uint8)


def isolate(image, key, threshold, parts):
    rgba = np.array(image.convert("RGBA"))
    if key == "sample":
        # Compare to the plate itself. A hue test also cuts out purple or pink art.
        rgb = rgba[:, :, :3].astype(np.int16)
        border = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
        matte = np.median(border, axis=0)
        rgba[np.abs(rgb - matte).max(axis=2) <= threshold, 3] = 0
        _despill_sample(rgba, rgb, matte)
    elif key != "alpha":
        rgb = rgba[:, :, :3].astype(np.int16)
        r, g, b = rgb.transpose(2, 0, 1)
        spill = g - np.maximum(r, b) if key == "green" else np.minimum(r, b) - g
        rgba[spill >= threshold, 3] = 0
        if key == "green":
            rgba[:, :, 1] = np.minimum(g, np.maximum(r, b) + 5)
        else:
            rgba[:, :, [0, 2]] -= np.clip(spill - 4, 0, 255).astype("uint8")[:, :, None]
    mask = (rgba[:, :, 3] > 0).astype("uint8")
    n, ids, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n <= 1:
        raise ValueError("Empty frame. Check the key color and threshold.")
    areas = stats[:, cv2.CC_STAT_AREA]
    keep = areas > 0.001 * mask.sum()
    if parts == "largest":
        keep[:] = False
        keep[1 + areas[1:].argmax()] = True
    if parts == "all":
        keep[:] = True
    keep[0] = False
    rgba[~keep[ids]] = 0
    return Image.fromarray(rgba), int(keep.sum()), int(areas[1:][~keep[1:]].sum())


def prepare(a):
    with Image.open(a.source) as src:
        im, _, _ = isolate(src, a.key, a.threshold, a.parts)
    crop = im.crop(im.getbbox())
    w, h = a.size
    if not 0 < a.fill <= 1 or min(w, h) * a.fill < 1:
        raise ValueError("--fill must be in (0,1]")
    crop = ImageOps.contain(
        crop, (round(w * a.fill), round(h * a.fill)), Image.Resampling.LANCZOS
    )
    plate = Image.new(
        "RGB", (w, h), "#00ff00" if a.background == "green" else "#ff00ff"
    )
    plate.paste(crop, ((w - crop.width) // 2, (h - crop.height) // 2), crop)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("xb") as f:
        plate.save(f, format="PNG")


def grid(a):
    cols, rows = a.grid
    if len(a.plates) != cols * rows:
        raise ValueError("Pass one prepared PNG per grid cell in reading order")
    with Image.open(a.plates[0]) as first:
        w, h = first.size
    board = Image.new("RGB", (cols * w, rows * h))
    for j, path in enumerate(a.plates):
        with Image.open(path) as tile:
            if tile.size != (w, h) or tile.convert("RGBA").getextrema()[3][0] != 255:
                raise ValueError(f"{path}: expected opaque {w}x{h} plate")
            board.paste(tile, (j % cols * w, j // cols * h))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("xb") as f:
        board.save(f, format="PNG")


def numbered(directory):
    paths = sorted(
        (p for p in directory.glob("*.png") if re.fullmatch(r"\d+", p.stem)),
        key=lambda p: int(p.stem),
    )
    if not paths or [int(p.stem) for p in paths] != list(range(len(paths))):
        raise ValueError("Expected contiguous numbered PNGs starting at 000.png")
    return paths


def palette_for(frames, count):
    # Learn from opaque samples across the whole take, excluding the key and padding.
    rgb = np.concatenate(
        [np.asarray(f)[np.asarray(f)[:, :, 3] > 127, :3] for f in frames]
    )
    if not len(rgb):  # A translucent canvas effect can have no opaque samples.
        rgb = np.concatenate(
            [np.asarray(f)[np.asarray(f)[:, :, 3] > 0, :3] for f in frames]
        )
    rgb = rgb[:: max(1, len(rgb) // 100000), :]
    swatch = Image.fromarray(rgb.reshape(-1, 1, 3)).quantize(colors=count)
    return np.array(swatch.getpalette()[: count * 3], dtype=np.uint8).reshape(-1, 3)


def apply_palette(frame, palette):
    data = np.array(frame)
    pixels = data[data[:, :, 3] > 0, :3]
    for i in range(0, len(pixels), 2048):
        block = pixels[i : i + 2048]
        dist = block[:, None, :].astype(np.int32) - palette
        block[:] = palette[(dist**2).sum(axis=2).argmin(axis=1)]
    data[data[:, :, 3] > 0, :3] = pixels
    return Image.fromarray(data)


def register(frames, cell, align, padding, scale=None):
    w, h = cell
    boxes = np.array([f.getbbox() for f in frames])
    left, top, right, bottom = boxes.T
    x, r = int(left.min()), int(right.max())
    baseline = int(bottom.max())
    height = int(max(bottom - top)) if align == "feet" else baseline - int(top.min())
    if padding < 1 or min(cell) <= 2 * padding:
        raise ValueError("Leave at least one pixel of transparent padding")
    if align == "canvas":
        if scale not in (None, 1) or any(f.size != tuple(cell) for f in frames):
            raise ValueError("Canvas alignment needs source-sized cells and scale 1")
        if min(x, int(top.min()), w - r, h - baseline) < padding:
            raise ValueError("Source artwork enters the requested canvas padding")
        return frames, 1.0
    factor = (
        scale
        if scale is not None
        else min((w - 2 * padding) / (r - x), (h - 2 * padding) / height)
    )
    dims = (max(1, round((r - x) * factor)), max(1, round(height * factor)))
    if factor <= 0 or dims[0] > w - 2 * padding or dims[1] > h - 2 * padding:
        raise ValueError("Requested scale would clip the motion")
    result = []
    for frame, foot in zip(frames, bottom):
        y = int(foot) if align == "feet" else baseline
        crop = frame.crop((x, y - height, r, y))
        # Filter premultiplied color to avoid black or green fringes.
        art = (
            crop.convert("RGBa").resize(dims, Image.Resampling.LANCZOS).convert("RGBA")
        )
        art.putalpha(art.getchannel("A").point(lambda a: 255 if a >= 96 else 0))
        if not art.getbbox():
            raise ValueError("Sprite vanished at target resolution")
        tile = Image.new("RGBA", cell)
        top_offset = (h - dims[1]) // 2 if align == "center" else h - padding - dims[1]
        tile.paste(art, ((w - dims[0]) // 2, top_offset), art)
        result.append(tile)
    return result, factor


def save_take(out, frames, a, source, diagnostics, scale):
    out.mkdir(parents=True, exist_ok=False)
    w, h = a.cell
    columns = min(a.columns, len(frames))
    sheet = Image.new(
        "RGBA", (columns * w, ((len(frames) + columns - 1) // columns) * h)
    )
    records, previews = [], []
    for i, frame in enumerate(frames):
        x, y = i % columns * w, i // columns * h
        sheet.paste(frame, (x, y))
        records.append(
            dict(
                source=source[i],
                rect=[x, y, w, h],
                bounds=frame.getbbox(),
                **diagnostics[i],
            )
        )
        bg = Image.new("RGB", a.cell, "#182442")
        bg.paste(frame, mask=frame)
        previews.append(bg)
    sheet.save(out / "sheet.png")
    for zoom in [1, 4]:
        seq = [
            p.resize((w * zoom, h * zoom), Image.Resampling.NEAREST) for p in previews
        ]
        seq[0].save(
            out / f"preview-{zoom}x.gif",
            save_all=True,
            append_images=seq[1:],
            duration=round(1000 / a.fps),
            disposal=2,
            **({"loop": 0} if a.loop else {}),
        )

    def difference(x, y):
        return float(np.abs(np.asarray(x, dtype=float) - np.asarray(y)).mean())

    steps = [difference(x, y) for x, y in pairwise(frames)]
    seam = difference(frames[-1], frames[0])
    data = {
        "image": "sheet.png",
        "cell": [w, h],
        "columns": columns,
        "frameCount": len(frames),
        "fps": a.fps,
        "loop": a.loop,
        "pivot": [
            w // 2,
            h // 2 if a.align in ("center", "canvas") else h - a.padding,
        ],
        "align": a.align,
        "scale": scale,
        "frames": records,
        "meanStep": float(np.mean(steps)) if steps else 0,
        "wrapDifference": seam,
    }
    (out / "sheet.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    print(
        out,
        len(frames),
        "frames; mean step {:.2f}, wrap {:.2f}".format(data["meanStep"], seam),
    )


def pack(a):
    files = numbered(a.source)
    stop = len(files) if a.stop is None else a.stop
    if not 0 <= a.start < stop <= len(files) or a.columns < 1 or a.fps <= 0:
        raise ValueError("Invalid range, column count or frame rate")
    if a.out.exists():
        raise ValueError("Choose a new output directory")
    cols, rows = a.grid
    source = list(range(a.start, stop))
    takes = [[] for _ in range(cols * rows)]
    diagnostics = [[] for _ in takes]
    with Image.open(files[0]) as first:
        expected = first.size
    if expected[0] % cols or expected[1] % rows:
        raise ValueError("Grid must divide frame dimensions")
    w, h = expected[0] // cols, expected[1] // rows
    for i in source:
        with Image.open(files[i]) as im:
            if im.size != expected:
                raise ValueError(f"Frame size changed at {i}")
            for j, take in enumerate(takes):
                x, y = j % cols * w, j // cols * h
                frame, n, removed = isolate(
                    im.crop((x, y, x + w, y + h)), a.key, a.threshold, a.parts
                )
                l, t, r, b = frame.getbbox()
                if l == 0 or t == 0 or r == w or b == h:
                    raise ValueError(
                        f"Frame {i}, subject {j}: touches border. Inspect crop/key."
                    )
                take.append(frame)
                diagnostics[j].append({"components": n, "discardedPixels": removed})
    prepared = [register(take, a.cell, a.align, a.padding, a.scale) for take in takes]
    palette = None
    if a.colors:
        if not 2 <= a.colors <= 256:
            raise ValueError("Use 2..256 colors")
        palette = palette_for([f for clip, _ in prepared for f in clip], a.colors)
    elif a.palette:
        values = json.loads(a.palette.read_text())
        if (
            not values
            or len(values) > 256
            or any(
                len(c) != 3 or any(type(v) != int or not 0 <= v <= 255 for v in c)
                for c in values
            )
        ):
            raise ValueError("Expected RGB byte triples")
        palette = np.array(values, dtype=np.uint8)
    for j, (frames, scale) in enumerate(prepared):
        if palette is not None:
            frames = [apply_palette(f, palette) for f in frames]
        folder = a.out if len(takes) == 1 else a.out / f"subject-{j}"
        save_take(folder, frames, a, source, diagnostics[j], scale)
    if palette is not None:
        (a.out / "palette.json").write_text(json.dumps(palette.tolist()) + "\n")


def contact(a):
    paths = numbered(a.source)
    sheet = Image.new("RGB", (8 * 144, ((len(paths) + 7) // 8) * 144), "#172440")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(paths):
        with Image.open(path) as im:
            tile = ImageOps.contain(im.convert("RGBA"), (141, 124))
            x, y = i % 8 * 144, i // 8 * 144
            sheet.paste(tile, (x, y), tile)
            draw.text((x + 4, y + 125), str(i))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("xb") as f:
        sheet.save(f, format="PNG")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    grid_parser = sub.add_parser("grid")
    grid_parser.add_argument("plates", type=Path, nargs="+")
    grid_parser.add_argument("--out", type=Path, required=True)
    grid_parser.add_argument("--grid", type=size, default="2x2")
    grid_parser.set_defaults(run=grid)
    for func in (prepare, contact, pack):
        p = sub.add_parser(func.__name__)
        p.set_defaults(run=func)
        p.add_argument("source", type=Path)
        p.add_argument("--out", required=True, type=Path)
        if func == contact:
            continue
        p.add_argument(
            "--key", choices=["green", "magenta", "sample", "alpha"], default="green"
        )
        p.add_argument("--threshold", type=int, default=25)
        p.add_argument("--parts", choices=["auto", "largest", "all"], default="auto")
        if func == prepare:
            p.add_argument("--size", type=size, default="1024x832")
            p.add_argument("--fill", type=float, default=0.73)
            p.add_argument(
                "--background", choices=["green", "magenta"], default="green"
            )
            continue
        p.add_argument("--cell", type=size, default="96x88")
        p.add_argument("--grid", type=size, default="1x1")
        p.add_argument(
            "--align",
            choices=["feet", "fixed", "center", "canvas"],
            default="feet",
            help="center fits the shared motion rectangle, canvas keeps native pixels and alpha",
        )
        p.add_argument("--padding", type=int, default=4)
        p.add_argument("--scale", type=float)
        p.add_argument("--start", type=int, default=0)
        p.add_argument("--stop", type=int)
        p.add_argument("--columns", type=int, default=8)
        p.add_argument("--loop", action="store_true")
        p.add_argument("--fps", type=float, default=16)
        colors = p.add_mutually_exclusive_group()
        colors.add_argument("--colors", type=int)
        colors.add_argument("--palette", type=Path)
    a = parser.parse_args()
    if not 1 <= getattr(a, "threshold", 25) <= 255:
        parser.error("threshold must be 1..255")
    a.run(a)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        raise SystemExit(str(e)) from e
