# Install AssetForge for 2D work

[Home](../../README.md) · [Design](STUDIO.md) · [Motion](MOTION.md) · [Export](EXPORT.md) · [QA](QA.md)

## 1. Choose the smallest setup

| Work | Client | ComfyUI | Weight group |
| --- | --- | --- | --- |
| Repack PNGs, remove a color key, preview examples | Yes | No | None |
| Create still art or key poses | Yes | Yes | `concept`, 16.27 GB |
| Animate your own approved artwork | Yes | Yes | `motion`, 38.03 GB |
| Full pipeline | Yes | Yes | `all`, 54.30 GB |

Numbers are decimal file sizes. Leave extra disk space for Python, PyTorch, package caches, work files and output. A fresh machine with 80–100 GB free is a practical starting point. The reference run used Windows, Python 3.12, 32 GB RAM, an RTX 4060 Ti with 16 GB VRAM and CUDA offload. These are observations, not minimum specs. Allow a system-managed page file. Linux commands below are equivalents, untested here.

Use Git and a 64-bit Python 3.12 installation. Commands assume you start in the repository root. If the repo is already checked out, skip the clone.

```sh
git clone https://github.com/doriansao/AssetForge.git
cd AssetForge
```

## 2. Set up the CPU client

On Windows PowerShell, use the interpreter paths directly. No activation or execution policy change is necessary.

```powershell
py -3.12 -m venv .cache/sprites
$py = ".cache/sprites/Scripts/python.exe"
& $py -m pip install -U pip
& $py -m pip install -r engines/animation/requirements.txt
& $py -m unittest discover -s engines/animation/tests -v
& $py engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --loop --colors 24 --out out/first-walk
```

Linux shell equivalent, with the client activated for the rest of the examples.

```sh
python3.12 -m venv .cache/sprites
. .cache/sprites/bin/activate
python -m pip install -U pip
python -m pip install -r engines/animation/requirements.txt
python -m unittest discover -s engines/animation/tests -v
python engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --loop --colors 24 --out out/first-walk
```

Expect `sheet.png` at 768×264, `sheet.json` with 23 frames, `palette.json` and two GIFs. Never reuse the same output folder. On Windows replace `python` in the other guides with `& $py` if the virtual environment is not active. Stop here for offline packing. No FFmpeg, engine project, Blender, external service or model account is needed for this path.

## 3. Reuse or install the ComfyUI server

Check `http://127.0.0.1:8188/system_stats`. If the server exists, locate its model root, skip installation and run the doctor after checking weights. A portable Windows installation usually has `ComfyUI/models` next to its runtime tree, not inside `python_embeded`. Check any configured extra model directories. AssetForge communicates over HTTP, so the client and server can use different interpreters.

For a new server, follow the [official manual installation guide](https://docs.comfy.org/installation/manual_install) and [PyTorch selector](https://pytorch.org/get-started/locally/). These commands reproduce the tested ComfyUI source revision. The GPU commands assume an NVIDIA driver compatible with the CUDA 13.0 wheels. Use `nvidia-smi` to check the GPU first. Pick an appropriate matching torch/torchvision pair if your machine differs. The graphs use core ComfyUI nodes, including [Wan first/last conditioning](https://docs.comfy.org/tutorials/video/wan/wan2_2). No Manager, third-party video wrapper, custom node pack or audio extension is required.

```powershell
git clone https://github.com/Comfy-Org/ComfyUI.git .cache/ComfyUI
git -C .cache/ComfyUI checkout eee59185ff4f43ae2d9ad122b245619d27d9daad
py -3.12 -m venv .cache/comfy-env
$server = ".cache/comfy-env/Scripts/python.exe"
& $server -m pip install -U pip
& $server -m pip install torch==2.14.0 torchvision==0.29.0 --index-url https://download.pytorch.org/whl/cu130
& $server -m pip install -r .cache/ComfyUI/requirements.txt
& $server -m pip check
& $server -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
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
