# AssetForge

Create a character, direct its performance, and export transparent 2D sprite sheets. AssetForge runs locally and produces PNG + JSON for any game engine. You can test the packer with the included frames on a CPU.

![Bell the cow, a ram, a pig and a duck walking in side profile](docs/images/animation/lineup.gif)

**[Install](docs/animation/INSTALL.md) · [Make your first sprite](docs/animation/STUDIO.md) · [Direct a performance](docs/animation/MOTION.md) · [Pack and integrate](docs/animation/EXPORT.md) · [Agent instructions](AGENTS.md)**

## How it works

| Stage | Default | What you approve |
| --- | --- | --- |
| Design | FLUX.2 Klein 4B + Minas2025 in ComfyUI | A single silhouette, colors, costume and pose |
| Direct | Reference-guided variations or your own PNGs | Start and end poses on matching canvases |
| Animate | Wan 2.2 I2V A14B, high and low noise experts with LightX2V | A whole-body take, contact timing and loop cut |
| Finish | Python, Pillow, NumPy and OpenCV | Keying, registration, palette, transparent sheet, timing and pivot |

**The interface between art and motion is a PNG.** Start from an illustration, another generator, a compatible LoRA, a hand-drawn pose or a 3D render. Wan sees the approved frames. Your game needs only the resulting assets.

## Try the exporter in two minutes

From the repository root with Python 3.11+ in a fresh environment, run the following. No GPU, model download, ComfyUI, game checkout or API key required for this example.

```sh
python -m pip install -r engines/animation/requirements.txt
python engines/animation/sheets.py pack docs/images/animation/input --loop --colors 24 --out out/first-walk
```

Open `out/first-walk/preview-4x.gif` and inspect the feet. The input is already trimmed to one stride. [Get the PNG](docs/images/animation/walk/sheet.png) · [Read the frame metadata](docs/images/animation/walk/sheet.json) · [View at 1×](docs/images/animation/walk/preview-1x.gif)

![An 18-frame transparent walk atlas, arranged in eight columns](docs/images/animation/walk/sheet.png)

## One cast, different performances

These characters were developed for Cowduction. Bell was the style reference for the rest of the cast. Each character was designed separately before the four were staged together. [See the exact seeds, start poses, motion prompts and take selections](docs/animation/MOTION.md).

**A sudden lift** · One 17-frame take between two poses. The preview repeats for comparison. Play it once in a game.

![Four characters bracing and reacting to a sudden upward pull](docs/images/animation/reactions.gif)

**Airborne struggle** · A 24-frame loop with independent acting. The game can move the sprite through the world while the character kicks and flaps.

![Four airborne characters reacting in distinct ways](docs/images/animation/acting.gif)

| Design and reference | Motion and delivery |
| --- | --- |
| [Klein image workflow](engines/animation/workflows/klein.json) | [Loop graph](engines/animation/workflows/wan-loop.json) · [Two-pose graph](engines/animation/workflows/wan-action.json) |
| [Pinned model downloads](engines/animation/models.json) | [Nine action recipes](engines/animation/actions.json) |
| [Change model, LoRA or style](docs/animation/STUDIO.md#change-the-style) | [Troubleshoot and verify](docs/animation/QA.md) |

## Other tools

This release keeps the AssetForge name. The default image and animation path is `engines/animation`. [Audio](docs/AUDIO.md), [3D meshes](docs/MESH.md) and [the original image tools and demos](LEGACY.md) remain available separately. They have independent dependencies. Skip their installers for the sprite workflow.

## Credits and licensing

Created by Dorian Butron. See the [repository license](LICENSE) and [existing credits](LEGACY.md#licences-and-attribution). Model weights have their own terms. Review the [source links](docs/animation/INSTALL.md#4-model-inventory) and your art rights before distributing a game. This repository contains recipes and examples, no model weights.
