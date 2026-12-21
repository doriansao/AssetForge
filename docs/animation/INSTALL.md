# Install AssetForge for 2D work

[Home](../../README.md) · [Design](STUDIO.md) · [Motion](MOTION.md) · [Export](EXPORT.md) · [QA](QA.md)

## 1. Choose the smallest setup

| Work | Client | ComfyUI | Weight group |
| --- | --- | --- | --- |
| Repack PNGs, remove a color key, preview examples | Yes | No | None |
| Create still art or key poses | Yes | Yes | `concept`, 16.27 GB |
| Animate your own approved artwork | Yes | Yes | `motion`, 38.03 GB |
| Generate both art and motion | Yes | Yes | `all`, 54.30 GB |
| Record an existing Godot animation with procedural music and effects | Yes, video profile | No | None |

Numbers are decimal file sizes. Leave extra disk space for Python, PyTorch, package caches, work files and output. A fresh machine with 80–100 GB free is a practical starting point. The reference run used Windows, Python 3.12, 32 GB RAM, an RTX 4060 Ti with 16 GB VRAM and CUDA offload. These are observations, not minimum specs. Allow a system-managed page file. Linux commands below are equivalents, untested here.

Use Git and a 64-bit Python 3.12 installation. Commands assume you start in the repository root. If the repo is already checked out, skip the clone.

```sh
git clone https://github.com/doriansao/AssetForge.git
cd AssetForge
```

## 2. Set up the CPU client

### Quick check

From the repository root, choose **one** command. [uv](https://docs.astral.sh/uv/getting-started/installation/) can fetch Python 3.12 when it is absent. Git, a Python launcher or uv, and first-run network access are host prerequisites. Opening the repository does not execute setup.

```sh
python tools/quickstart.py --install
uv run --python 3.12 tools/quickstart.py --install
```

The first command assumes `python` is 3.12. On Windows `py -3.12` works when `py -0p` lists that interpreter. Use the uv command if the launcher cannot find it. The helper creates or updates only `.cache/sprites` using the [tested client constraints](../../engines/animation/constraints-312.txt). It runs pip check, tests and a real 16-frame pack under a fresh `out/quickstart-*`. Omit `--install` to verify existing packages without pip downloads. A CPU check may skip the Godot integration test if Godot is unavailable.

### Video check

Use a graphical desktop. Install [Godot 4](https://godotengine.org/download/) and [FFmpeg with FFprobe](https://ffmpeg.org/download.html) on PATH, or supply the Godot executable with `--godot` or `ASSETFORGE_GODOT`. FFmpeg needs libx264 and AAC. Both standard and .NET Godot work for the GDScript example.

```sh
python tools/quickstart.py --install --video
```

**Windows x64, no system video tools required.** These commands also work on a new clone without running the CPU setup first. They use [Godot 4.7.2](https://github.com/microsoft/winget-pkgs/tree/master/manifests/g/GodotEngine/GodotEngine/4.7.2) and [Gyan FFmpeg 9.0.2](https://github.com/microsoft/winget-pkgs/tree/master/manifests/g/Gyan/FFmpeg/9.0.2). The optional downloader verifies both ZIP hashes before publishing the executables in `.cache/video-tools`. It leaves system PATH and any existing tool directory alone. Skip the first command on repeat runs.

```powershell
uv run --python 3.12 tools/video_tools.py
uv run --python 3.12 tools/quickstart.py --install --portable --full
```

Substitute a working Python 3.12 command for `uv run --python 3.12` if preferred. `--portable` selects those private binaries for this run. `--video` or `--portable` records two seconds by default. `--full` records 1,800 frames at 60 fps, 1080 × 1920. Check `check.mp4`, `check.godot.log`, the walk atlas, the generated Godot project, editable score, WAVs and markers in the printed folder. The test checks the decoded sprite moves and the soundtrack has signal. It uses the included knight and a generated Moonfall score, without GPU generation or AudioCraft. See [production settings](PRODUCTION.md#arcade-reference-settings).

For subsequent PowerShell examples set `$py = ".cache/sprites/Scripts/python.exe"`. In a POSIX shell use `. .cache/sprites/bin/activate`. The client is separate from the server below.

If Godot exits with Windows status `0xC0000005` after reporting both completed reimport and editor layout, the importer prints the diagnostic and retries once. A second failure, an earlier crash or a logged error stops the run. Inspect the terminal output before treating a failed import as a working installation.

### Manual alternative

On Windows PowerShell, use the interpreter paths directly. No activation or execution policy change is necessary.

```powershell
py -3.12 -m venv .cache/sprites
$py = ".cache/sprites/Scripts/python.exe"
& $py -m pip install -U pip
& $py -m pip install -r engines/animation/requirements.txt -c engines/animation/constraints-312.txt
& $py -m unittest discover -s engines/animation/tests -v
& $py engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --loop --colors 24 --out out/first-walk
```

Linux shell equivalent, with the client activated for the rest of the examples.

```sh
python3.12 -m venv .cache/sprites
. .cache/sprites/bin/activate
python -m pip install -U pip
python -m pip install -r engines/animation/requirements.txt -c engines/animation/constraints-312.txt
python -m unittest discover -s engines/animation/tests -v
python engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --loop --colors 24 --out out/first-walk
```

Expect `sheet.png` at 768×176, `sheet.json` with 16 frames, `palette.json` and two GIFs. Never reuse the same output folder. On Windows replace `python` in the other guides with `& $py` if the virtual environment is not active. Stop here for offline packing. No FFmpeg, engine project, Blender, external service or model account is needed for this path.

## 3. Reuse or install the ComfyUI server

### Automated AI setup

Choose `concept` for stills, `motion` for animation from an existing image, or `all` for both. Use Python 3.12 or prefix these script paths with `uv run --python 3.12`. The first command only inspects Python, NVIDIA hardware, the loopback port and file sizes. The second is the complete first run for a new NVIDIA machine with Git and a CUDA 13.0 compatible driver.

```sh
python tools/setup_ai.py --group all
python tools/setup_ai.py --group all --install --download --start
```

If weights already exist, **add `--models "path/to/ComfyUI/models"` before installing**. The helper uses that directory directly. It verifies SHA-256, preserves mismatches and resumes partial downloads. Without a supplied root the new server uses `.cache/ComfyUI/models`. Only `--download` fetches missing weights. Python packages and the pinned server source require network access during setup.

The default endpoint is `http://127.0.0.1:8188`. Set `COMFY_URL` to a different loopback port when needed. On an occupied port the helper checks the running service with the workflow doctor. Without an explicit model directory it skips all local weight operations, even with `--download`. If the service is unrelated, select a free port and retry. No existing process is stopped.

With a free port the installer creates separate client and server environments, checks PyTorch on the GPU and starts ComfyUI in the foreground. Leave that terminal running and run `& $py engines/animation/forge.py doctor --group all` in another PowerShell terminal using the same endpoint and group. Omit `--start` for a startup check that exits. Use `--install --prepare-server` for a server-only boot check even if the port is occupied or weights are absent. For other GPU stacks use an existing compatible service or the manual instructions below.

For a playable test without a GPU or weights, see [Arcade](../../demos/arcade/README.md).

### Manual server setup

Check `http://127.0.0.1:8188/system_stats`. If the server exists, locate its model root, skip installation and run the doctor after checking weights. A portable Windows installation usually has `ComfyUI/models` next to its runtime tree, not inside `python_embeded`. Check any configured extra model directories. AssetForge communicates over HTTP, so the client and server can use different interpreters.

For a new server, follow the [official manual installation guide](https://docs.comfy.org/installation/manual_install) and [PyTorch selector](https://pytorch.org/get-started/locally/). These commands reproduce the tested ComfyUI source revision. The GPU commands assume an NVIDIA driver compatible with the CUDA 13.0 wheels. Use `nvidia-smi` to check the GPU first. Pick an appropriate matching torch/torchvision pair if your machine differs. The graphs use core ComfyUI nodes, including [Wan first/last conditioning](https://docs.comfy.org/tutorials/video/wan/wan2_2). No Manager, third-party video wrapper, custom node pack or audio extension is required.

```powershell
git init .cache/ComfyUI
git -C .cache/ComfyUI fetch --depth 1 https://github.com/Comfy-Org/ComfyUI.git eee59185ff4f43ae2d9ad122b245619d27d9daad
git -C .cache/ComfyUI checkout --detach FETCH_HEAD
& $py -m venv .cache/comfy-env
$server = ".cache/comfy-env/Scripts/python.exe"
& $server -m pip install -U pip
& $server -m pip install torch==2.14.0 torchvision==0.29.0 --index-url https://download.pytorch.org/whl/cu130
& $server -m pip install -r .cache/ComfyUI/requirements.txt
& $server -m pip check
& $server -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
& $server .cache/ComfyUI/main.py --quick-test-for-ci --listen 127.0.0.1 --disable-all-custom-nodes --reserve-vram 1 --preview-method none --disable-auto-launch
```

Linux uses the same Git commands, `python3.12 -m venv .cache/comfy-env` and `.cache/comfy-env/bin/python` as the server interpreter. Use the wheel index for your platform. Do not share the old AudioCraft or TRELLIS virtual environments. The server dependencies are managed separately by ComfyUI.

## 4. Model inventory

The machine-readable [manifest](../../engines/animation/models.json) has an exact repository revision, download URL, byte count, destination and SHA-256 for every file. URLs point to the published weights on Hugging Face. Check upstream model terms for the intended project.

| Group | Path under your model root | Source |
| --- | --- | --- |
| concept | `diffusion_models/flux-2-klein-4b.safetensors` | [Klein 4B](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B) |
| concept | `text_encoders/qwen_3_4b.safetensors` | [Klein encoder](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B) |
| concept | `vae/flux2-vae.safetensors` | [FLUX.2 VAE](https://huggingface.co/Comfy-Org/Flux-2-Dev) |
| concept | `loras/minas_pixel_klein4b.safetensors` | [Minas2025](https://huggingface.co/minas2025/klein-4b-pixelart-lora), root `pytorch_lora_weights.safetensors` renamed locally |
| motion | `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` | [Wan repack](https://huggingface.co/Comfy-Org/Wan-2.2) |
| motion | `vae/wan_2.1_vae.safetensors` | Same Wan repack |
| motion | `diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` | Same Wan repack |
| motion | `diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors` | Same Wan repack |
| motion | `loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors` | Same Wan repack |
| motion | `loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors` | Same Wan repack |

The Klein and FLUX.2 Dev repositories have different files named `flux2-vae.safetensors`. The manifest matches the actual VAE used in the example. Do not replace an existing same-name file silently. Wan uses the 2.1 VAE with the **2.2 I2V** experts. T2V and the 5B model require other graphs.

## 5. Download missing files

Set the root to the actual `models` directory. Pick `concept`, `motion` or `all`. `plan` performs local checks only, `download` reuses verified files, and `verify` fails if any selected file is missing or differs. Reading the full 54 GB for verification takes time.

```powershell
$models = ".cache/ComfyUI/models"
$group = "all"
& $py engines/animation/models.py plan $models --group $group
& $py engines/animation/models.py download $models --group $group
& $py engines/animation/models.py verify $models --group $group
```

```sh
python engines/animation/models.py plan .cache/ComfyUI/models --group all
python engines/animation/models.py download .cache/ComfyUI/models --group all
python engines/animation/models.py verify .cache/ComfyUI/models --group all
```

With a network interruption rerun the download command. Staging files end in `.part`. A partial response appends only at the requested offset. A server that ignores ranges triggers a full restart. Invalid completed downloads stay separate from installed weights. If a different revision already exists at the final path, point the installer at a separate model root or relocate the conflicting file after reviewing it. Do not run two installers into the same directory. For a manual install open each manifest URL, save as its local path, then run `verify`. The client does not scan other drives or use credentials. A restricted repository requires authorized manual access via its provider.

## 6. Start locally and verify

Use a second terminal for this long-running process, from the AssetForge root. Start after the model downloads so the server indexes them.

```powershell
& .cache/comfy-env/Scripts/python.exe .cache/ComfyUI/main.py --listen 127.0.0.1 --port 8188 --disable-all-custom-nodes --reserve-vram 1 --preview-method none --disable-auto-launch
```

```sh
.cache/comfy-env/bin/python .cache/ComfyUI/main.py --listen 127.0.0.1 --port 8188 --disable-all-custom-nodes --reserve-vram 1 --preview-method none --disable-auto-launch
```

From the client terminal run `python engines/animation/forge.py doctor --group all` or the matching subset. Expect a GPU and OK for the selected graph names. Doctor checks node availability and the filenames exposed by the server. The manifest verifier checks file contents. Neither is a rendering test. Go to [the first render](STUDIO.md).

To use a different local port, set `$env:COMFY_URL="http://127.0.0.1:8192"` in PowerShell or `export COMFY_URL=http://127.0.0.1:8192` in a shell. Input PNGs and prompts go to this endpoint. The downloader accesses the Internet only when asked for missing weights. Once installed, the documented generation path can run locally. Stop only a server you launched, using Ctrl+C in its terminal after the queue finishes.
