# AssetForge

**Make animated 2D characters with local ComfyUI workflows.** Design a sprite with FLUX.2 Klein 4B and Minas2025, direct its movement with Wan 2.2, then export transparent PNG sheets and JSON for your game.

[Install](docs/animation/INSTALL.md) • [Design](docs/animation/STUDIO.md) • [Animate](docs/animation/MOTION.md) • [Export](docs/animation/EXPORT.md) • [Agent guide](AGENTS.md)

For aircraft banking, Godot animation imports, the audio doctor, score editing and direct FFmpeg recording, see the [production workflow](docs/animation/PRODUCTION.md).

## First run for humans and agents

From the repository root, with Python 3.12, run `python tools/quickstart.py --install`. This creates an isolated client, runs the animation tests and packs the included knight walk. No model downloads. Use `uv run --python 3.12 tools/quickstart.py --install` if you have uv instead of a 3.12 launcher.

For video, follow the [portable setup and full replay check](docs/animation/INSTALL.md#video-check). The [arcade production recipe](docs/animation/PRODUCTION.md#arcade-reference-settings) covers the four soundtrack presets, graphics settings and recording. Git includes examples and workflows. Python environments, executables, model weights and completed gameplay projects are separate.

For [AI generation](docs/animation/INSTALL.md#automated-ai-setup), start with `python tools/setup_ai.py --group concept` to inspect the machine. Use `motion` for Wan or `all` for both workflows.

Try [four playable Godot examples](demos/arcade/README.md) with `python tools/quickstart.py --install --arcade` and Godot 4 on PATH. They include a shooter, a platformer, a beat 'em up and a match-three game. [Fresh installation checks](.github/workflows/ci.yml) run on pushes and pull requests.

## Walk

![Knight, wizard, goblin, Ent and lion walking](docs/images/animation/party-walk.gif)

The knight marches under a bobbing plume, the wizard keeps his orb steady, the goblin takes quick steps and the Ent shifts its weight between roots. The lion uses one continuous stride taken from a whole-character Wan render.

## Idle

![Five characters at rest](docs/images/animation/party-idle.gif)

Play this loop while the character waits for input. The four heroes stay upright and alert. The breeze moves the knight's plume and the Ent's leaves while the lion swishes its tail. Start the loops at different frames to avoid synchronized movement.

## Attack

[Add attack effects in Godot](docs/animation/ATTACK_FX.md) with a contact flash for punches and kicks or a sword trail that follows the animated blade. Try the included knight track without generating new art.

![Knight sword, wizard staff, goblin wrench, Ent and lion attacks](docs/images/animation/party-attack.gif)

Each attack has its own pose and camera framing. The knight brings a longsword down, the wizard channels magic through a crystal staff, and the goblin swings a heavy wrench. The Ent swings both arms down and the lion snaps its jaws. [See how to direct each attack](docs/animation/MOTION.md#combat-poses).

## Damage

![Five hit reactions and recoveries](docs/images/animation/party-damage.gif)

A short recoil returns each character to its starting pose. Play once when a hit lands, then let the game resume idle or movement.

## Death

![Five characters collapsing into their final poses](docs/images/animation/party-death.gif)

Each character has a separate fallen pose. Wan connects the upright and fallen silhouettes. Hold frame 24 until the game removes or revives the character. The gallery pauses there and restarts for review.

## Victory

![A victory celebration for all five characters](docs/images/animation/party-victory.gif)

The four heroes celebrate together. The lion has its own victory roar. Each clip loops independently, so you can play the celebration for just the winner.

## Download the sprite sheets

Each cell links to the transparent atlas and its matching frame data. The gallery synchronizes different walk lengths for comparison. Click a character name for the original walk timing.

| Character | Walk | Idle | Attack | Damage | Death | Victory |
| --- | --- | --- | --- | --- | --- | --- |
| [Knight](docs/images/animation/stride-knight.gif) | [PNG](docs/images/animation/walk/sheet.png) [JSON](docs/images/animation/walk/sheet.json) | [PNG](docs/images/animation/idle/knight/sheet.png) [JSON](docs/images/animation/idle/knight/sheet.json) | [PNG](docs/images/animation/attack/knight/sheet.png) [JSON](docs/images/animation/attack/knight/sheet.json) | [PNG](docs/images/animation/damage/knight/sheet.png) [JSON](docs/images/animation/damage/knight/sheet.json) | [PNG](docs/images/animation/death/knight/sheet.png) [JSON](docs/images/animation/death/knight/sheet.json) | [PNG](docs/images/animation/victory/knight/sheet.png) [JSON](docs/images/animation/victory/knight/sheet.json) |
| [Wizard](docs/images/animation/stride-wizard.gif) | [PNG](docs/images/animation/walk/wizard/sheet.png) [JSON](docs/images/animation/walk/wizard/sheet.json) | [PNG](docs/images/animation/idle/wizard/sheet.png) [JSON](docs/images/animation/idle/wizard/sheet.json) | [PNG](docs/images/animation/attack/wizard/sheet.png) [JSON](docs/images/animation/attack/wizard/sheet.json) | [PNG](docs/images/animation/damage/wizard/sheet.png) [JSON](docs/images/animation/damage/wizard/sheet.json) | [PNG](docs/images/animation/death/wizard/sheet.png) [JSON](docs/images/animation/death/wizard/sheet.json) | [PNG](docs/images/animation/victory/wizard/sheet.png) [JSON](docs/images/animation/victory/wizard/sheet.json) |
| [Goblin](docs/images/animation/stride-goblin.gif) | [PNG](docs/images/animation/walk/goblin/sheet.png) [JSON](docs/images/animation/walk/goblin/sheet.json) | [PNG](docs/images/animation/idle/goblin/sheet.png) [JSON](docs/images/animation/idle/goblin/sheet.json) | [PNG](docs/images/animation/attack/goblin/sheet.png) [JSON](docs/images/animation/attack/goblin/sheet.json) | [PNG](docs/images/animation/damage/goblin/sheet.png) [JSON](docs/images/animation/damage/goblin/sheet.json) | [PNG](docs/images/animation/death/goblin/sheet.png) [JSON](docs/images/animation/death/goblin/sheet.json) | [PNG](docs/images/animation/victory/goblin/sheet.png) [JSON](docs/images/animation/victory/goblin/sheet.json) |
| [Ent](docs/images/animation/stride-ent.gif) | [PNG](docs/images/animation/walk/ent/sheet.png) [JSON](docs/images/animation/walk/ent/sheet.json) | [PNG](docs/images/animation/idle/ent/sheet.png) [JSON](docs/images/animation/idle/ent/sheet.json) | [PNG](docs/images/animation/attack/ent/sheet.png) [JSON](docs/images/animation/attack/ent/sheet.json) | [PNG](docs/images/animation/damage/ent/sheet.png) [JSON](docs/images/animation/damage/ent/sheet.json) | [PNG](docs/images/animation/death/ent/sheet.png) [JSON](docs/images/animation/death/ent/sheet.json) | [PNG](docs/images/animation/victory/ent/sheet.png) [JSON](docs/images/animation/victory/ent/sheet.json) |
| [Lion](docs/images/animation/stride-lion.gif) | [PNG](docs/images/animation/walk/lion/sheet.png) [JSON](docs/images/animation/walk/lion/sheet.json) | [PNG](docs/images/animation/idle/lion/sheet.png) [JSON](docs/images/animation/idle/lion/sheet.json) | [PNG](docs/images/animation/attack/lion/sheet.png) [JSON](docs/images/animation/attack/lion/sheet.json) | [PNG](docs/images/animation/damage/lion/sheet.png) [JSON](docs/images/animation/damage/lion/sheet.json) | [PNG](docs/images/animation/death/lion/sheet.png) [JSON](docs/images/animation/death/lion/sheet.json) | [PNG](docs/images/animation/victory/lion/sheet.png) [JSON](docs/images/animation/victory/lion/sheet.json) |

All 30 sheets use 96 by 88 pixel cells at 16 fps with a bottom-center pivot at (48, 84). Walk, idle and victory loop. Attacks and deaths run for 25 frames, damage for 17. Use the JSON frame count to skip empty atlas cells. Time damage and projectiles separately in your game.

## Try the exporter on a CPU

For manual setup, start in the repository root with Python 3.12 in a fresh virtual environment. The included knight frames are already trimmed to one complete stride. This example needs no GPU or model downloads.

```sh
python -m pip install -r engines/animation/requirements.txt -c engines/animation/constraints-312.txt
python engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --loop --colors 24 --out out/first-walk
```

![Knight walk sheet with two rows of eight frames](docs/images/animation/walk/sheet.png)

Open `out/first-walk/preview-4x.gif` to inspect the loop. Import `sheet.png` as eight columns of 96 by 88 pixels. Read the 16 rectangles in `sheet.json` in order, place the pivot at (48, 84), and play at 16 fps. The palette file lets you reuse those 24 colors for another action.

## Make your own cast

1. **Set up the tools.** [Install the client and ComfyUI](docs/animation/INSTALL.md), then [check the model inventory](engines/animation/models.json). Download only the groups needed for your task.
2. **Pick a design.** Start with the [five character presets](engines/animation/cast.json), use [another model or LoRA](docs/animation/STUDIO.md#change-the-style), or supply your own PNG.
3. **Direct the motion.** Use the [loop workflow](engines/animation/workflows/wan-loop.json) for repeating strides or the [two-pose workflow](engines/animation/workflows/wan-action.json) for a controlled transition. [Review the poses](docs/animation/QA.md) before packing.
4. **Ship the frames.** [Export the sheet and metadata](docs/animation/EXPORT.md). Keep the character's world movement in your game and check the pivot at gameplay scale.

For automation, start with [AGENTS.md](AGENTS.md). Separate guides cover [audio](docs/AUDIO.md), [3D meshes](docs/MESH.md) and [legacy tools](LEGACY.md).

Created by Dorian Butron. See the [license](LICENSE) and [credits](LEGACY.md#licences-and-attribution). Model weights have separate terms. Review the [model sources](docs/animation/INSTALL.md#4-model-inventory) before distributing a game.
