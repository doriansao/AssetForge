# AssetForge

**Turn a character design into animated 2D sprites.** Run ComfyUI locally, direct the motion with Wan 2.2, and export transparent PNG sheets with frame coordinates, timing and pivots.

![Silver knight, blue wizard, goblin rogue, autumn Ent and golden lion walking in profile](docs/images/animation/fantasy-walk.gif)

[Install ComfyUI and models](docs/animation/INSTALL.md) | [Design a character](docs/animation/STUDIO.md) | [Animate](docs/animation/MOTION.md) | [Export](docs/animation/EXPORT.md) | [Agent guide](AGENTS.md)

## Five ways to move

The knight sets the style for the party. FLUX.2 Klein 4B with the Minas2025 LoRA created each character on a separate canvas. A magenta background keeps the goblin's green skin intact when the exporter removes the background.

The banner synchronizes five different strides for comparison. Open a name below to see that character's own timing at 16 fps.

| Character | What to watch | Walk sheet and metadata |
| --- | --- | --- |
| [Knight](docs/images/animation/stride-knight.gif) | The heavy boots alternate under a steady helmet. The cape follows the shoulder swing across a one-second loop. | [16 frames](docs/images/animation/walk/sheet.png) / [JSON](docs/images/animation/walk/sheet.json) |
| [Wizard](docs/images/animation/stride-wizard.gif) | The beard moves with the stride while the orb stays in hand. A separate solo take keeps the orb steady across the loop. | [18 frames](docs/images/animation/walk/wizard/sheet.png) / [JSON](docs/images/animation/walk/wizard/sheet.json) |
| [Goblin](docs/images/animation/stride-goblin.gif) | Short steps and a forward lean give the smallest fighter a quick gait. | [15 frames](docs/images/animation/walk/goblin/sheet.png) / [JSON](docs/images/animation/walk/goblin/sheet.json) |
| [Ent](docs/images/animation/stride-ent.gif) | Broad steps shift the trunk's weight. Watch the branches follow the shoulders. | [15 frames](docs/images/animation/walk/ent/sheet.png) / [JSON](docs/images/animation/walk/ent/sheet.json) |
| [Lion](docs/images/animation/stride-lion.gif) | Front and rear paws plant in sequence. The tail swings behind the hips without leaving the cell. | [18 frames](docs/images/animation/walk/lion/sheet.png) / [JSON](docs/images/animation/walk/lion/sheet.json) |

## Attacks

![Knight punch, wizard orb thrust, goblin jab, Ent strike and lion paw swipe](docs/images/animation/fantasy-attack.gif)

The four fighters share a single 2-by-2 Wan take. The lion gets a separate canvas to leave room for its tail and reaching paw. Each attack plays once, including recovery. The preview repeats with a short pause.

| Attacker | Suggested cue, counting from frame 0 | Attack sheet and metadata |
| --- | --- | --- |
| Knight | **7** - The armored fist reaches the impact flash. | [25 frames](docs/images/animation/attack/knight/sheet.png) / [JSON](docs/images/animation/attack/knight/sheet.json) |
| Wizard | **6** - The orb flashes as the arm extends. Spawn a spell here. | [25 frames](docs/images/animation/attack/wizard/sheet.png) / [JSON](docs/images/animation/attack/wizard/sheet.json) |
| Goblin | **6** - The jab reaches forward before the arm pulls back. | [25 frames](docs/images/animation/attack/goblin/sheet.png) / [JSON](docs/images/animation/attack/goblin/sheet.json) |
| Ent | **8** - The wooden fist hits after a slower wind-up. | [25 frames](docs/images/animation/attack/ent/sheet.png) / [JSON](docs/images/animation/attack/ent/sheet.json) |
| Lion | **15** - The raised paw sweeps forward during the roar. | [25 frames](docs/images/animation/attack/lion/sheet.png) / [JSON](docs/images/animation/attack/lion/sheet.json) |

These cues are starting points for game logic. The JSON describes the artwork and timing. Define damage, projectile spawns and collision in your engine.

[Reproduce the lion and attacks](docs/animation/MOTION.md#animate-a-lion-and-direct-attacks) | [Inspect all 13 motion recipes](engines/animation/actions.json)

## Victory and defense

![Four fighters celebrating in place](docs/images/animation/fantasy-victory.gif)

**Victory.** One Wan take produces four independent 24-frame loops. Split the grid in reading order and play the celebration for the winning character.

| Knight | Wizard | Goblin | Ent |
| --- | --- | --- | --- |
| [24 frames](docs/images/animation/victory/knight/sheet.png) / [JSON](docs/images/animation/victory/knight/sheet.json) | [24 frames](docs/images/animation/victory/wizard/sheet.png) / [JSON](docs/images/animation/victory/wizard/sheet.json) | [24 frames](docs/images/animation/victory/goblin/sheet.png) / [JSON](docs/images/animation/victory/goblin/sheet.json) | [24 frames](docs/images/animation/victory/ent/sheet.png) / [JSON](docs/images/animation/victory/ent/sheet.json) |

**Knight guard.** Guide the character from a [ready stance](docs/images/animation/knight-start.png) into a [defensive pose](docs/images/animation/guard.png) using two images. Play the transition once and hold the last frame until the player releases guard.

![Knight moving into guard](docs/images/animation/knight-guard.gif)

[17 frames](docs/images/animation/guard/sheet.png) / [JSON](docs/images/animation/guard/sheet.json) | [Build a two-pose action](docs/animation/MOTION.md#direct-a-transition-between-poses)

## Try the exporter on a CPU

Start in the repository root with Python 3.11 or newer in a fresh virtual environment. The included knight frames are already trimmed to one complete stride. This example needs no GPU or model downloads.

```sh
python -m pip install -r engines/animation/requirements.txt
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
