"""Offline checks from any Python. --repair uses a system Python 3.11."""

import argparse
import json
import os
import shutil
import subprocess
import sys

import paths


def requirements():
    lines = (paths.ENGINE / "requirements.txt").read_text().splitlines()
    return dict(
        line.strip().split("==")
        for line in lines
        if "==" in line and not line.startswith("#")
    )


def mismatches(installed):
    return [
        f"{p}=={v}"
        for p, v in requirements().items()
        if installed.get(p, "").split("+")[0] != v.split("+")[0]
        or ("+" in v and installed.get(p) != v)
    ]


def run(args):
    try:
        result = subprocess.run(
            args, text=True, capture_output=True, timeout=150, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(exc)
        return ""
    if result.returncode:
        print(result.stderr[-1600:])
        return ""
    return result.stdout.strip()


def inventory(exe):
    data = run(
        [
            exe,
            "-c",
            "import sys,json,importlib.metadata as m; print(json.dumps([sys.version.split()[0],{d.name.lower().replace('_','-'):d.version for d in m.distributions()}]))",
        ]
    )
    if not data:
        return "", {}
    return json.loads(data)


def repair_runtime(env, version):
    if sys.version_info[:2] != (3, 11) or sys.prefix != sys.base_prefix:
        raise SystemExit("Run repair with a system Python 3.11 (Windows: py -3.11).")
    if env.exists():
        cfg = env / "pyvenv.cfg"
        if not cfg.is_file() or "version = 3.11." not in cfg.read_text():
            raise SystemExit(
                "Refusing to change an unrecognized or incompatible environment."
            )
        backup = cfg.with_suffix(".cfg.bak")
        if not backup.exists():
            shutil.copy2(cfg, backup)
        if not version:
            subprocess.run(
                [sys.executable, "-m", "venv", "--upgrade", "--without-pip", env],
                check=True,
            )
    else:
        subprocess.run([sys.executable, "-m", "venv", env], check=True)


def install(exe, needs):
    if not run([exe, "-m", "pip", "--version"]):
        subprocess.run([exe, "-m", "ensurepip"], check=True)
    pip = [exe, "-m", "pip", "install"]
    for group in ("torch", "other", "craft"):
        packages = [p for p in needs if category(p) == group]
        if not packages:
            continue
        flags = {
            "torch": ["--extra-index-url", "https://download.pytorch.org/whl/cu121"],
            "other": [],
            "craft": ["--no-deps"],
        }[group]
        subprocess.run(pip + flags + packages, check=True)


def category(pin):
    name = pin.split("==")[0]
    if name in ("torch", "torchaudio", "xformers"):
        return "torch"
    return "craft" if name == "audiocraft" else "other"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repair",
        action="store_true",
        help="restore venv and install missing or mismatched pins",
    )
    args = parser.parse_args()
    env = paths.ENGINE / "venv"
    exe = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    version, packages = inventory(exe)
    print("Audio Python", version or "unavailable", exe, flush=True)
    if args.repair:
        repair_runtime(env, version)
        version, packages = inventory(exe)
        if not version.startswith("3.11."):
            raise SystemExit("Python 3.11 required")
        needs = mismatches(packages)
        if needs:
            print("Restoring", needs, flush=True)
            install(exe, needs)
            version, packages = inventory(exe)
    for name in ("musicgen-medium", "audiogen-medium"):
        root = paths.CACHE / "audiocraft" / ("models--facebook--" + name) / "snapshots"
        cached = any(
            all(
                (p / f).is_file() and (p / f).stat().st_size > 0
                for f in ("state_dict.bin", "compression_state_dict.bin")
            )
            for p in root.glob("*")
        )
        print(name, "weights present" if cached else "weights not found locally")
    if not version.startswith("3.11.") or mismatches(packages):
        print("Unmet pins", mismatches(packages))
        raise SystemExit("Use system Python 3.11 with doctor.py --repair")
    check = run(
        [
            exe,
            "-c",
            "import torch,torchaudio,numpy,soundfile,xformers,av; from audiocraft.models import MusicGen,AudioGen; print(torch.__version__,torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')",
        ]
    )
    if not check:
        raise SystemExit("Import check failed. Inspect the error above.")
    print("OK", version, check)


if __name__ == "__main__":
    main()
