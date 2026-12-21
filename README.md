# AssetForge

Create a character, direct its performance, and export transparent 2D sprite sheets. AssetForge runs locally and produces PNG + JSON for any game engine. You can test the packer with the included frames on a CPU.

![A knight, wizard, goblin and Ent march in side profile](docs/images/animation/lineup.gif)

**[Install](docs/animation/INSTALL.md) Â· [Make your first sprite](docs/animation/STUDIO.md) Â· [Direct a performance](docs/animation/MOTION.md) Â· [Pack and integrate](docs/animation/EXPORT.md) Â· [Agent instructions](AGENTS.md)**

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
python engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --loop --colors 24 --out out/first-walk
```

Open `out/first-walk/preview-4x.gif` and inspect the feet. The input is already trimmed to one stride. [Get the PNG](docs/images/animation/walk/sheet.png) Â· [Read the frame metadata](docs/images/animation/walk/sheet.json) Â· [View at 1Ã—](docs/images/animation/walk/preview-1x.gif)

![A 23-frame transparent walk atlas, arranged in eight columns](docs/images/animation/walk/sheet.png)

## Meet the party

The **knight** sets the art direction. The wizard, goblin and Ent were generated individually using the knight as a visual reference. Their magenta backgrounds preserve the goblinâ€™s green skin. [Explore the prompts and seeds](engines/animation/cast.json) or [follow the full walkthrough](docs/animation/MOTION.md).

**Victory** Â· A single Wan take animates four heroes on a 2Ã—2 grid. Split them back into independent sheets for your game.

![The knight cheers, the wizard lifts a glowing orb, the goblin laughs and the Ent raises its branch fists](docs/images/animation/victory.gif)

## Download the transparent sheets

| Character | Walk | Victory |
| --- | --- | --- |
| Knight | [23 frames](docs/images/animation/walk/sheet.png) · [JSON](docs/images/animation/walk/sheet.json) | [24 frames](docs/images/animation/victory/knight/sheet.png) · [JSON](docs/images/animation/victory/knight/sheet.json) |
| Wizard | [18 frames](docs/images/animation/walk/wizard/sheet.png) · [JSON](docs/images/animation/walk/wizard/sheet.json) | [24 frames](docs/images/animation/victory/wizard/sheet.png) · [JSON](docs/images/animation/victory/wizard/sheet.json) |
| Goblin | [15 frames](docs/images/animation/walk/goblin/sheet.png) · [JSON](docs/images/animation/walk/goblin/sheet.json) | [24 frames](docs/images/animation/victory/goblin/sheet.png) · [JSON](docs/images/animation/victory/goblin/sheet.json) |
| Ent | [15 frames](docs/images/animation/walk/ent/sheet.png) · [JSON](docs/images/animation/walk/ent/sheet.json) | [24 frames](docs/images/animation/victory/ent/sheet.png) · [JSON](docs/images/animation/victory/ent/sheet.json) |

**Guard stance** Â· Different start and end poses direct a 17-frame move from idle to defense. [Starting pose](docs/images/animation/knight-start.png) Â· [Ending pose](docs/images/animation/guard.png) Â· [17 frames](docs/images/animation/guard/sheet.png) · [JSON](docs/images/animation/guard/sheet.json)

![Knight transitioning into a guard stance](docs/images/animation/guard.gif)

| Design and reference | Motion and delivery |
| --- | --- |
| [Klein image workflow](engines/animation/workflows/klein.json) | [Loop graph](engines/animation/workflows/wan-loop.json) Â· [Two-pose graph](engines/animation/workflows/wan-action.json) |
| [Pinned model downloads](engines/animation/models.json) | [Ten action recipes](engines/animation/actions.json) |
| [Change model, LoRA or style](docs/animation/STUDIO.md#change-the-style) | [Troubleshoot and verify](docs/animation/QA.md) |

## Other tools

This release keeps the AssetForge name. The default image and animation path is `engines/animation`. [Audio](docs/AUDIO.md), [3D meshes](docs/MESH.md) and [the original image tools and demos](LEGACY.md) remain available separately. They have independent dependencies. Skip their installers for the sprite workflow.

## Credits and licensing

Created by Dorian Butron. See the [repository license](LICENSE) and [existing credits](LEGACY.md#licences-and-attribution). Model weights have their own terms. Review the [source links](docs/animation/INSTALL.md#4-model-inventory) and your art rights before distributing a game. This repository contains recipes and examples, no model weights.
