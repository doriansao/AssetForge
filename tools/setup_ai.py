"""Install the AssetForge AI client, pinned ComfyUI and selected weights."""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from quickstart import ENGINE, PY, ROOT, client, run

REVISION = "eee59185ff4f43ae2d9ad122b245619d27d9daad"
REPO = "https://github.com/Comfy-Org/ComfyUI.git"
SERVER = ROOT / ".cache/ComfyUI"
ENV = ROOT / ".cache/comfy-env"
SERVER_PY = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def endpoint(url):
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in ("127.0.0.1", "localhost")
        or parsed.username is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or not parsed.port
    ):
        raise ValueError("Use http://127.0.0.1:PORT for COMFY_URL")
    return parsed.port


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(2)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def gpu():
    if not shutil.which("nvidia-smi"):
        return ""
    result = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader",
        ],
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def inventory(root, group):
    items = json.loads((ROOT / ENGINE / "models.json").read_text())
    missing = 0
    pending = 0
    for item in items:
        if group not in ("all", item["group"]):
            continue
        target = root / item["path"]
        if target.exists():
            if target.stat().st_size != item["bytes"]:
                raise ValueError(f"Unexpected size, preserving {target}")
            continue
        part = target.with_suffix(target.suffix + ".part")
        size = part.stat().st_size if part.exists() else 0
        if size > item["bytes"]:
            raise ValueError(f"Oversized partial file, preserving {part}")
        missing += item["bytes"] - size
        pending += 1
    return missing, pending


def install_server():
    if not SERVER.exists():
        with tempfile.TemporaryDirectory(dir=SERVER.parent) as work:
            stage = Path(work) / "ComfyUI"
            run("git", "init", "--quiet", stage)
            run("git", "-C", stage, "fetch", "--depth", "1", REPO, REVISION)
            run("git", "-C", stage, "checkout", "--detach", "FETCH_HEAD")
            stage.rename(SERVER)
    if (
        not (SERVER / ".git").exists()
        or subprocess.check_output(
            ["git", "-C", SERVER, "rev-parse", "HEAD"], text=True
        ).strip()
        != REVISION
    ):
        raise ValueError(f"Preserving another ComfyUI checkout at {SERVER}")
    if not ENV.exists():
        run(PY, "-m", "venv", ENV)
    if not (ENV / "pyvenv.cfg").is_file() or not SERVER_PY.is_file():
        raise ValueError(f"Preserving unrecognized server environment {ENV}")
    run(
        SERVER_PY,
        "-c",
        "import sys; sys.exit(0 if sys.version_info[:2] == (3,12) and sys.prefix != sys.base_prefix else 'Expected Python 3.12 venv')",
    )
    pip = [SERVER_PY, "-m", "pip", "install"]
    run(*pip, "--upgrade", "pip")
    run(
        *pip,
        "torch==2.14.0",
        "torchvision==0.29.0",
        "--index-url",
        "https://download.pytorch.org/whl/cu130",
    )
    run(*pip, "-r", SERVER / "requirements.txt")
    run(SERVER_PY, "-m", "pip", "check")
    run(
        SERVER_PY,
        "-c",
        "import torch; print(torch.__version__, torch.cuda.get_device_name(0))",
    )


def server_command(port, root):
    command = [
        SERVER_PY,
        SERVER / "main.py",
        "--listen",
        "127.0.0.1",
        "--port",
        str(port),
        "--disable-all-custom-nodes",
        "--reserve-vram",
        "1",
        "--preview-method",
        "none",
        "--disable-auto-launch",
    ]
    if root != (SERVER / "models").resolve():
        config = ROOT / ".cache/assetforge-models.json"
        # JSON is also valid YAML for ComfyUI's extra-model-paths reader.
        folders = ("diffusion_models", "text_encoders", "loras", "vae")
        config.write_text(
            json.dumps(
                {
                    "assetforge": {
                        "base_path": str(root),
                        **{name: name for name in folders},
                    }
                }
            ),
            encoding="utf-8",
        )
        command += ["--extra-model-paths-config", config]
    return command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=["concept", "motion", "all"], required=True)
    parser.add_argument(
        "--models", type=Path, help="Existing or intended ComfyUI models directory"
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Provision client and, when needed, NVIDIA server",
    )
    parser.add_argument(
        "--download", action="store_true", help="Fetch missing weights for this group"
    )
    parser.add_argument(
        "--start", action="store_true", help="Run the local server in the foreground"
    )
    parser.add_argument(
        "--prepare-server",
        action="store_true",
        help="Provision a separate server without starting it even if the port is occupied",
    )
    args = parser.parse_args()
    if (args.download or args.start or args.prepare_server) and not args.install:
        parser.error(
            "Use --install to make changes. Without it the command only inspects."
        )
    if args.prepare_server and args.start:
        parser.error("Choose either --prepare-server or --start")
    port = endpoint(os.getenv("COMFY_URL", "http://127.0.0.1:8188"))
    os.environ["COMFY_URL"] = f"http://127.0.0.1:{port}"
    active = listening(port)
    device = gpu()
    print("Python", sys.version.split()[0], sys.executable)
    print("NVIDIA", device or "not detected")
    print(os.environ["COMFY_URL"], "occupied" if active else "available")
    root = (args.models or SERVER / "models").resolve()
    reuse = active and not args.prepare_server
    if reuse and not args.models:
        print(
            "Port occupied. Supply --models to verify or download local files, or select a free COMFY_URL for a separate server.",
            flush=True,
        )
        if args.install:
            client(False, True)
            run(PY, ENGINE / "forge.py", "doctor", "--group", args.group)
        return
    missing, pending = inventory(root, args.group)
    print(
        f"{args.group}: {pending} pending, {missing / 1e9:.3f} GB remaining by size under {root}",
        flush=True,
    )
    if not args.install:
        return
    if not reuse and not device:
        parser.error(
            "Automatic local installation needs NVIDIA CUDA 13.0. See INSTALL.md for other hardware."
        )
    if args.download and missing:
        parent = next(p for p in [root, *root.parents] if p.exists())
        if shutil.disk_usage(parent).free < missing:
            parser.error(f"Insufficient free space under {parent}")
    client(False, True)
    model_args = [root, "--group", args.group]
    run(PY, ENGINE / "models.py", "plan", *model_args)
    if not reuse:
        install_server()
    if args.download and pending:
        run(PY, ENGINE / "models.py", "download", *model_args)
    elif pending:
        print("Weights still missing. Repeat with --download to fetch this group.")
        if not args.prepare_server:
            raise SystemExit(1)
    if reuse:
        run(PY, ENGINE / "forge.py", "doctor", "--group", args.group)
        return
    cmd = server_command(port, root)
    if args.start:
        if listening(port):
            raise ValueError(f"Port {port} became occupied. No server started.")
        run(*cmd)
    else:
        run(*cmd, "--quick-test-for-ci")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc)) from exc
