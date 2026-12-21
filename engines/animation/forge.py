"""AssetForge: local ComfyUI sprite concepts and whole-character motion."""

import argparse
import hashlib
import io
import json
import os
import time
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent
SERVER = os.getenv("COMFY_URL", "http://127.0.0.1:8188").rstrip("/")


CAST = json.loads((ROOT / "cast.json").read_text(encoding="utf8"))
RECIPES = json.loads((ROOT / "actions.json").read_text(encoding="utf8"))


def graph(name):
    return json.loads((ROOT / "workflows" / (name + ".json")).read_text())


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")


def node(kind, **inputs):
    return {"class_type": kind, "inputs": inputs}


def upload(path):
    data = path.read_bytes()
    filename = hashlib.sha256(data).hexdigest() + ".png"
    response = requests.post(
        SERVER + "/upload/image",
        timeout=90,
        files={"image": (filename, data, "image/png")},
        data={"subfolder": "assetforge", "type": "input"},
    )
    response.raise_for_status()
    item = response.json()
    return "/".join(filter(None, [item.get("subfolder"), item["name"]]))


def get(route, **params):
    response = requests.get(SERVER + route, params=params, timeout=90)
    response.raise_for_status()
    return response


def check(nodes, info):
    errors = set()
    for key, n in nodes.items():
        kind = n["class_type"]
        if kind not in info:
            errors.add("missing node " + kind)
            continue
        required = info[kind]["input"]["required"]
        for field in ("unet_name", "clip_name", "vae_name", "lora_name"):
            if field not in n["inputs"]:
                continue
            choice = required[field]
            options = (
                choice[0]
                if isinstance(choice[0], list)
                else choice[1].get("options", [])
            )
            if n["inputs"][field] not in options:
                errors.add(f"{key}: server cannot find {n['inputs'][field]}")
    if errors:
        raise ValueError("\n".join(sorted(errors)))


def receive(job, out, count, timeout):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        record = get("/history/" + job).json().get(job)
        if record:
            if record["status"]["status_str"] != "success":
                raise RuntimeError(str(record["status"]["messages"])[-1800:])
            images = record["outputs"]["out"]["images"]
            if len(images) != count:
                raise ValueError(f"Expected {count} frames, received {len(images)}")
            for i, item in enumerate(images):
                data = get("/view", **item).content
                with Image.open(io.BytesIO(data)) as frame:
                    frame.save(out / f"{i:03}.png")
            print(f"{out}: {count} PNGs")
            return
        time.sleep(1)
    raise TimeoutError(f"{job} still pending. Use fetch before submitting again.")


def submit(nodes, out, count, args):
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "workflow.json", nodes)
    if args.dry_run:
        return
    check(nodes, get("/object_info").json())
    response = requests.post(SERVER + "/prompt", json={"prompt": nodes}, timeout=90)
    if not response.ok:
        raise RuntimeError(response.text[:1800])
    job = response.json()["prompt_id"]
    print("Queued", job, flush=True)
    write_json(out / "job.json", {"id": job, "count": count, "server": SERVER})
    receive(job, out, count, args.timeout)


def concept(a):
    g = graph("klein")
    if a.prompt:
        g["text"]["inputs"]["text"] = a.prompt
    if a.lora == "none":
        del g["lora"]
        g["guide"]["inputs"]["model"] = ["net", 0]
    else:
        g["lora"]["inputs"].update(lora_name=a.lora, strength_model=a.strength)
    if a.reference:
        if not a.prompt:
            raise ValueError("Describe the reference edit with --prompt")
        g["source"] = node(
            "LoadImage", image=a.reference.name if a.dry_run else upload(a.reference)
        )
        g["reference"] = node("VAEEncode", pixels=["source", 0], vae=["vae", 0])
        for side in ["positive", "negative"]:
            guide = g["guide"]["inputs"]
            g[side + "_ref"] = node(
                "ReferenceLatent", conditioning=guide[side], latent=["reference", 0]
            )
            guide[side] = [side + "_ref", 0]
    for key in ["canvas", "sigmas"]:
        g[key]["inputs"].update(width=a.size[0], height=a.size[1])
    for i in range(a.count):
        g["noise"]["inputs"]["noise_seed"] = a.seed + i
        submit(g, a.out if a.count == 1 else a.out / str(a.seed + i), 1, a)


def animate(a):
    if a.frames < 5 or a.frames % 4 != 1:
        raise ValueError("Wan length must be 4n+1, e.g. 17 or 37")
    g = graph("wan-action" if a.end else "wan-loop")
    for name, path in [("start", a.start), ("end", a.end)]:
        if path:
            with Image.open(path) as im:
                if im.size[0] * a.size[1] != im.size[1] * a.size[0]:
                    raise ValueError(
                        f"{path}: match the video aspect ratio with prepare first"
                    )
                if im.convert("RGBA").getextrema()[3][0] < 255:
                    raise ValueError("Flatten transparency with prepare first")
            g[name]["inputs"]["image"] = path.name if a.dry_run else upload(path)
    if a.prompt:
        g["pos"]["inputs"]["text"] = a.prompt
    g["video"]["inputs"].update(length=a.frames, width=a.size[0], height=a.size[1])
    for key in ["high", "low"]:
        g[key]["inputs"]["noise_seed"] = a.seed
    submit(g, a.out, a.frames, a)


def size(value):
    w, h = map(int, value.lower().split("x"))
    if min(w, h) < 1:
        raise ValueError("Dimensions must be positive")
    return w, h


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    for kind in ["concept", "animate"]:
        c = commands.add_parser(kind)
        c.add_argument("--out", required=True, type=Path)
        c.add_argument("--dry-run", action="store_true")
        c.add_argument("--timeout", type=int, default=3600)
        c.add_argument("--prompt")
        if kind == "concept":
            c.add_argument("--reference", type=Path)
            c.add_argument("--lora", default="minas_pixel_klein4b.safetensors")
            c.add_argument("--strength", type=float, default=0.0625)
            c.add_argument("--count", type=int, default=1)
            c.add_argument("--character", choices=CAST)
            c.add_argument("--seed", type=int)
            c.add_argument("--size", type=size, default="512x512")
        else:
            c.add_argument("start", type=Path)
            c.add_argument("--end", type=Path)
            c.add_argument("--recipe", choices=RECIPES, default="walk")
            c.add_argument("--seed", type=int)
            c.add_argument("--frames", type=int)
            c.add_argument("--size", type=size)
    c = commands.add_parser("doctor")
    c.add_argument("--group", choices=["concept", "motion", "all"], default="all")
    c = commands.add_parser("fetch")
    c.add_argument("out", type=Path)
    a = p.parse_args()
    if a.command == "concept":
        preset = CAST[a.character or "knight"]
        if a.seed is None:
            a.seed = preset["seed"]
        if a.character:
            if a.character != "knight" and not a.reference:
                p.error("Use --reference with the knight master for this cast preset")
            if a.prompt:
                p.error("Choose --character or a custom --prompt")
            a.prompt = preset["prompt"]
    if a.command == "animate":
        recipe = RECIPES[a.recipe]
        for name in ("frames", "seed"):
            if getattr(a, name) is None:
                setattr(a, name, recipe[name])
        a.size = a.size or size(recipe["size"])
        if not a.prompt:
            if bool(a.end) != (recipe["start"] != recipe["end"]):
                p.error("Match the recipe endpoints or supply a custom --prompt")
            a.prompt = recipe["prompt"]
    if a.command == "fetch":
        job = json.loads((a.out / "job.json").read_text())
        if job["server"] != SERVER:
            p.error("Set COMFY_URL to the original server")
        receive(job["id"], a.out, job["count"], 3600)
    elif a.command == "doctor":
        info = get("/object_info").json()
        print(get("/system_stats").json()["devices"][0]["name"])
        for name in ["klein", "klein-reference", "wan-loop", "wan-action"]:
            if a.group in ("all", "concept" if name.startswith("klein") else "motion"):
                check(graph(name), info)
                print(name, "OK")
    else:
        if any(n % 16 for n in a.size) or getattr(a, "count", 1) < 1:
            p.error("Use multiples of 16 and a positive count")
        if a.out.exists():
            p.error("Choose a new output directory")
        (concept if a.command == "concept" else animate)(a)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError) as e:
        raise SystemExit(str(e)) from e
