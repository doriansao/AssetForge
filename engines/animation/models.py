"""Fetch only missing pinned files into an existing ComfyUI model root."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import requests


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def install(root, item, mode):
    target = root / item["path"]
    size = item["bytes"]
    if target.exists():
        if target.stat().st_size != size or digest(target) != item["sha256"]:
            raise ValueError(
                f"{target}: unexpected contents. Preserved. Check the revision or use a separate root."
            )
        print("verified", target)
        return 0
    print("missing", target, f"{size / 1e9:.3f} GB", flush=True)
    if mode != "download":
        return size
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    offset = part.stat().st_size if part.exists() else 0
    if offset < size:
        if shutil.disk_usage(target.parent).free < size - offset:
            raise ValueError(f"Insufficient space for {target}")
        headers = {"Range": f"bytes={offset}-"} if offset else {}
        with requests.get(
            item["url"], headers=headers, stream=True, timeout=(20, 180)
        ) as r:
            r.raise_for_status()
            if r.status_code == 206 and not r.headers.get(
                "Content-Range", ""
            ).startswith(f"bytes {offset}-"):
                raise ValueError("Unexpected byte range")
            with part.open("ab" if r.status_code == 206 else "wb") as stream:
                for chunk in r.iter_content(4 * 1024 * 1024):
                    stream.write(chunk)
    if part.stat().st_size != size or digest(part) != item["sha256"]:
        raise ValueError(f"Invalid download: {part}. Inspect it before retrying.")
    if target.exists():
        raise ValueError(f"{target} appeared during download. Preserved.")
    part.rename(target)
    print("installed", target)
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["plan", "download", "verify"])
    p.add_argument("root", type=Path, help="ComfyUI/models directory")
    p.add_argument("--group", choices=["concept", "motion", "all"], default="all")
    args = p.parse_args()
    items = json.loads(Path(__file__).with_name("models.json").read_text())
    missing = sum(
        install(args.root, m, args.mode)
        for m in items
        if args.group in (m["group"], "all")
    )
    print(f"{missing / 1e9:.3f} GB remaining")
    if missing and args.mode == "verify":
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        raise SystemExit(str(e)) from e
