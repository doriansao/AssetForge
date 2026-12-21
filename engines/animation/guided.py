"""Generate a Wan sequence through explicit key poses, preserving exact endpoints."""

import argparse
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

if __package__:
    from . import forge
else:
    import forge


def generate(plan, out, dry_run=False, timeout=3600):
    spec = json.loads(plan.read_text(encoding="utf-8-sig"))
    poses = spec["poses"]
    if len(poses) < 2:
        raise ValueError("Supply at least two poses")
    paths = []
    size = None
    for i, p in enumerate(poses):
        path = plan.parent / p["image"]
        with Image.open(path) as im:
            if size is None:
                size = im.size
            if (
                im.format != "PNG"
                or im.size != size
                or any(n % 16 for n in size)
                or im.convert("RGBA").getextrema()[3][0] != 255
            ):
                raise ValueError("Use opaque PNGs of equal size, multiples of 16")
        if i and (
            type(p["steps"]) is not int
            or p["steps"] < 4
            or p["steps"] % 4
            or not p.get("prompt", "").strip()
        ):
            raise ValueError(
                "Each transition needs a prompt and a positive multiple of four frame intervals"
            )
        paths.append(path)
    seed = int(spec["seed"])
    out.mkdir(parents=True, exist_ok=False)
    sequence = out / "frames"
    sequence.mkdir()
    index = 0
    for i, (p, path) in enumerate(zip(poses, paths)):
        if i:
            segment = out / f"segment-{i:02}"
            forge.animate(
                SimpleNamespace(
                    start=paths[i - 1],
                    end=path,
                    size=size,
                    frames=p["steps"] + 1,
                    seed=seed + i - 1,
                    prompt=p["prompt"],
                    out=segment,
                    dry_run=dry_run,
                    timeout=timeout,
                )
            )
            if not dry_run:
                for j in range(1, p["steps"]):
                    shutil.copyfile(
                        segment / f"{j:03}.png", sequence / f"{index + j:03}.png"
                    )
            index += p["steps"]
        if not dry_run:
            shutil.copyfile(path, sequence / f"{index:03}.png")
        p["frame"] = index
    forge.write_json(out / "timeline.json", spec)
    print(index + 1, "frames", [p["frame"] for p in poses])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--dry-run", action="store_true")
    cli.add_argument("--timeout", type=int, default=3600)
    generate(**vars(cli.parse_args()))
