"""Normalize packed sprite colors against one transparent master across actions."""

import argparse
import itertools
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

if __package__:
    from . import motion, sheets
else:
    import motion
    import sheets


def visible(frame):
    rgba = np.asarray(frame.convert("RGBA"))
    rgb = rgba[rgba[:, :, 3] > 0, :3]
    if not len(rgb):
        raise ValueError("No visible pixels")
    return rgb


def groups(pixels):
    # Use broad hue families so changes to one material (e.g. white boots)
    # don't change the shading of all other materials.
    h, s, v = cv2.cvtColor(pixels.reshape(1, -1, 3), cv2.COLOR_RGB2HSV)[0].astype(int).T
    return np.where(v < 28, 13, np.where(s < 54, 12, ((h + 7) // 15) % 12))


def match(pixels, reference):
    ids = groups(pixels)
    lab = cv2.cvtColor(pixels.reshape(1, -1, 3), cv2.COLOR_RGB2LAB)[0]
    for key, goal in reference.items():
        region = ids == key
        if region.sum() < 16:
            continue
        block = lab[region].astype(float)
        # Bound the corrections when the visible proportions change.
        levels = np.percentile(block[:, 0], [10, 50, 90])
        knots, indices = np.unique(levels, return_index=True)
        delta = np.clip(goal[:, 0] - levels, -35, 35)
        block[:, 0] += np.interp(block[:, 0], knots, delta[indices])
        block[:, 1:] += np.clip(goal[1, 1:] - np.median(block[:, 1:], axis=0), -12, 12)
        lab[region] = np.clip(block, 0, 255).round().astype(np.uint8)
    return lab


class Palette:
    def __init__(self, master, colors=64):
        if not 2 <= colors <= 256:
            raise ValueError("Use 2..256 colors")
        rgb = visible(master)
        self.colors = sheets.palette_for([master.convert("RGBA")], colors)
        self.lab = cv2.cvtColor(self.colors.reshape(1, -1, 3), cv2.COLOR_RGB2LAB)[
            0
        ].astype(np.int32)
        ids = groups(rgb)
        lab = cv2.cvtColor(rgb.reshape(1, -1, 3), cv2.COLOR_RGB2LAB)[0]
        self.reference = {
            k: np.percentile(lab[ids == k], [10, 50, 90], axis=0)
            for k in np.unique(ids)
            if (ids == k).sum() >= 16
        }

    def apply(self, frame):
        colors = match(visible(frame), self.reference)
        rgba = np.array(frame.convert("RGBA"))
        mapped = np.empty_like(colors)
        for i in range(0, len(colors), 4096):
            diff = colors[i : i + 4096, None, :] - self.lab
            mapped[i : i + 4096] = self.colors[
                np.argmin(np.sum(diff * diff, axis=2), axis=1)
            ]
        rgba[rgba[:, :, 3] > 0, :3] = mapped
        return Image.fromarray(rgba)


def stabilize(sheet, reference, out, colors=64, pin_below=None):
    data, frames = motion.load_sheet(sheet)
    if out.exists():
        raise FileExistsError(out)
    with Image.open(reference) as image:
        palette = Palette(image, colors)
    with Image.open(sheet.parent / data["image"]) as src:
        atlas = Image.new("RGBA", src.size)
    w, h = data["cell"]
    if pin_below is not None and not 0 < pin_below < h:
        raise ValueError("Choose a pin row inside the cell")
    processed = []
    for frame, record in zip(frames, data["frames"]):
        result = palette.apply(frame)
        if pin_below is not None and processed:
            result.paste(processed[0].crop((0, pin_below, w, h)), (0, pin_below))
        record["bounds"] = result.getbbox()
        atlas.paste(result, tuple(record["rect"][:2]))
        processed.append(result)

    def difference(a, b):
        return float(np.abs(np.asarray(a, dtype=float) - np.asarray(b)).mean())

    steps = [difference(a, b) for a, b in itertools.pairwise(processed)]
    data.update(
        image="sheet.png",
        meanStep=float(np.mean(steps)) if steps else 0,
        wrapDifference=difference(processed[-1], processed[0]),
    )
    out.mkdir(parents=True)
    atlas.save(out / "sheet.png")
    (out / "sheet.json").write_text(json.dumps(data, indent=2) + "\n")
    (out / "palette.json").write_text(json.dumps(palette.colors.tolist()) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sheet", type=Path)
    cli.add_argument(
        "--reference",
        required=True,
        type=Path,
        help="Transparent master PNG shared by all actions",
    )
    cli.add_argument("--colors", type=int, default=64)
    cli.add_argument(
        "--pin-below",
        type=int,
        help="Idle only. Keep the first frame from this row downward.",
    )
    cli.add_argument("--out", required=True, type=Path)
    stabilize(**vars(cli.parse_args()))
