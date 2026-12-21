"""Render orthographic roll views of an extruded RGBA sprite, then pack a native atlas."""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import sheets
from PIL import Image


def relief(image, depth=None):
    rgba = np.asarray(image)
    mask = (rgba[:, :, 3] > 0).astype("uint8")
    if not mask.any():
        raise ValueError("Empty sprite")
    if depth is not None:
        if depth.size != image.size:
            raise ValueError("Depth map must match the sprite")
        return np.asarray(depth.convert("L"), dtype=float) / 255
    # Round thin wings and build up the centerline fuselage.
    d = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    width = image.width
    x = (np.arange(width) + 0.5 - width / 2) / width
    return np.sqrt(np.minimum(d / (width * 0.12), 1)) * (
        0.22 + 0.78 * np.exp(-((x / 0.14) ** 2))
    )


def render(image, height, angle, thickness):
    """Rotate opaque columns about Y. Keep the frontmost sample of each projected ray."""
    if angle == 0:
        return image.copy()
    if abs(angle) >= 85 or thickness <= 0:
        raise ValueError("Use angles within ±85 and positive thickness")
    w, h = image.size
    rgba = np.asarray(image)
    y, x = np.nonzero(rgba[:, :, 3])
    z = height[y, x] * thickness
    cos, sin = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    dz = np.gradient(height, axis=1)[y, x] * thickness
    # A directional key light and edge highlight rotate with the surface normals.
    nx = (sin - dz * cos) / np.sqrt(1 + dz**2)
    nz = (cos + dz * sin) / np.sqrt(1 + dz**2)
    light = np.clip(0.53 + 0.57 * nz - 0.34 * nx, 0.48, 1.28)
    pixels = rgba[y, x].astype(float)
    pixels[:, :3] *= light[:, None]
    pixels[:, :3] += ((np.maximum(0, -nx) ** 6) * 24)[:, None]
    result = np.zeros_like(rgba)
    # Orthographic roll has no vertical displacement. Sample sides down to a common underside.

    depth = np.full((h, w), -np.inf)
    for step in range(int(np.ceil(thickness * 1.3)) + 1):
        zz = np.maximum(z - step, -thickness * 0.18)
        u = np.rint((x + 0.5 - w / 2) * cos + zz * sin + w / 2 - 0.5).astype(int)
        if np.any((u < 0) | (u >= w)):
            raise ValueError("Bank crosses canvas. Increase margins.")
        distance = zz * cos - (x + 0.5 - w / 2) * sin
        np.maximum.at(depth, (y, u), distance)
        ids = np.flatnonzero(distance >= depth[y, u])
        color = pixels[ids].copy()
        if step:
            color[:, :3] *= np.array([0.34, 0.45, 0.62]) * (
                1 - 0.35 * step / (thickness * 1.3)
            )
        result[y[ids], u[ids]] = np.clip(color, 0, 255).astype("uint8")
    return Image.fromarray(result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--depth", type=Path)
    p.add_argument("--thickness", type=float, help="height in pixels")
    p.add_argument("--limit", type=float, default=42)
    p.add_argument("--steps", type=int, default=4, help="views per side")
    a = p.parse_args()
    if a.steps < 1 or not 0 < a.limit < 85:
        p.error("Invalid angle range")
    image = Image.open(a.source).convert("RGBA")
    height = relief(image, Image.open(a.depth) if a.depth else None)
    thickness = a.thickness if a.thickness is not None else image.width * 0.135
    angles = np.linspace(-a.limit, a.limit, 2 * a.steps + 1)
    a.out.mkdir(parents=True, exist_ok=False)
    raw = a.out / "raw"
    raw.mkdir()
    for i, angle in enumerate(angles):
        render(image, height, angle, thickness).save(raw / f"{i:03}.png")
    sheet = a.out / "atlas"
    sheets.pack(
        SimpleNamespace(
            source=raw,
            out=sheet,
            key="alpha",
            threshold=25,
            parts="all",
            cell=image.size,
            grid=(1, 1),
            align="canvas",
            padding=1,
            scale=None,
            start=0,
            stop=None,
            columns=min(5, len(angles)),
            loop=False,
            fps=24,
            colors=None,
            palette=None,
        )
    )
    path = sheet / "sheet.json"
    meta = json.loads(path.read_text())
    meta.update(angles=angles.tolist(), thickness=thickness)
    path.write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
