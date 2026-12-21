# Design a fantasy party

[Setup](INSTALL.md) · [Motion](MOTION.md) · [Export](EXPORT.md) · [QA](QA.md)

Run from the AssetForge root with the client environment active. In PowerShell replace `python` with `& $py` as described in setup. Use a fresh folder for each take.

## First render

```sh
python engines/animation/forge.py doctor --group concept
python engines/animation/forge.py concept --out out/knight/design
```

The default is a silver knight with a scarlet plume, seed 8542. Review `000.png` before moving on. The folder includes `workflow.json` and `job.json`. Each render can vary across machines. The following are the actual selected masters.

| Knight | Wizard | Goblin | Ent | Lion |
| --- | --- | --- | --- | --- |
| ![Knight](../images/animation/knight.png) | ![Wizard](../images/animation/wizard.png) | ![Goblin](../images/animation/goblin.png) | ![Ent](../images/animation/ent.png) | ![Lion](../images/animation/lion.png) |

The saturated pink is intentional. Magenta keying keeps the goblin's green skin and the Ent's amber leaves. The source can have slightly varying background shades. Use the preparation step below to normalize it. The general-purpose sheet tool defaults to green, so pass both magenta flags for this party.

## Build the cast

Approve one silhouette first, then use it as a visual reference for the others. [cast.json](../../engines/animation/cast.json) contains the exact design prompts, seeds and suggested fill for each party member. These commands use the included knight so they can run independently.

```sh
python engines/animation/forge.py concept --character wizard --reference docs/images/animation/knight.png --out out/wizard/design
python engines/animation/forge.py concept --character goblin --reference docs/images/animation/knight.png --out out/goblin/design
python engines/animation/forge.py concept --character ent --reference docs/images/animation/knight.png --out out/ent/design
python engines/animation/forge.py concept --character lion --reference docs/images/animation/knight.png --out out/lion/design
```

The presets select wizard 8552, goblin 8561, Ent 8571 and lion 8803. To try alternate seeds add `--seed 8800 --count 3`. This creates subdirectories 8800, 8801 and 8802. Compare the candidates with the master at actual size and enlarged. Watch the number of hands, the helmet opening, the wizard's orb, ear shape and branches. Re-roll a flawed pose before animation.

## Design your own hero

Use `--prompt` instead of `--character` for a custom subject. Include the LoRA trigger, facing, anatomy, proportions, accessory, camera, key and margin. Keep the initial design on a single canvas.

```sh
python engines/animation/forge.py concept --count 6 --seed 1200 --prompt "pxlrt, 64x64 pixel art character. One fantasy ranger in strict side profile facing right. Teal hood, bronze shoulder armor, dark boots, one russet scarf trailing behind. Relaxed pose, two distinct boots. Bold outline, flat cel shading. Full body centered with margin. Pure magenta background, no shadow, no lettering." --out out/ranger/designs
```

For a second **pose of the same character**, specify what changes and lock the design. This prompt produced the knight's guard source. The staged result is included as [guard.png](../images/animation/guard.png).

```sh
python engines/animation/forge.py concept --reference docs/images/animation/knight.png --seed 8670 --prompt "pxlrt, redraw the exact same little silver blue knight with gold visor and red plume, in a NEW ACTION POSE. He crouches down low, BOTH KNEES deeply bent, feet wide apart, leaning forward ready to leap, fists clenched in front of his chest, red cape flying back horizontally to the left. Strict side view facing RIGHT. Preserve helmet, plume, colors, short proportions, crisp pixel clusters. Whole body isolated, solid flat pure magenta background, no shadow, no words." --out out/knight/guard-design
python engines/animation/sheets.py prepare out/knight/guard-design/000.png --key magenta --background magenta --fill 0.8 --out out/knight/guard.png
```

For a prop, lock structural features such as door position, roof pitch and hinges. To animate a light, supply two otherwise identical plates and ask for localized illumination. Keep rotating mounts and attached equipment on separate layers if the game needs to aim them precisely.

## Change the style

- **Minas2025** uses `pxlrt` and `--strength 0.0625` with this exact adapter file. That unusually small number is intentional. The words 64×64 describe the visual style. The actual concept canvas is 512×512.
- **Another Klein 4B model-only LoRA** goes under `ComfyUI/models/loras`. Use its exact server-listed name, its own trigger and its recommended strength. Do not load an SDXL, Schnell, Klein 9B or Wan adapter on Klein 4B. The default doctor validates the bundled profile. Submitting a replacement graph validates the actual replacement filename.
- **No LoRA** uses `--lora none`. Also replace the default prompt so it does not include the old trigger.
- **Another generator** can supply an opaque chroma PNG or a cutout with real alpha. Skip `concept`, run `prepare`, and use the same motion and packing commands. A different model family needs a matching tokenizer, conditioning, latent and sampler graph. Keep that generator outside the Klein graph unless all these are compatible.

```sh
python engines/animation/forge.py concept --lora none --size 768x512 --prompt "Hand painted side-view blue ceramic wind-up bird, gold feet, right-facing profile, centered on a uniform magenta background, no shadows" --out out/bird/design
python engines/animation/forge.py concept --lora my-klein4b-style.safetensors --strength 0.7 --prompt "YOUR_TRIGGER, one side-view arcade robot facing right, full body, lime key" --dry-run --out out/robot/plan
```

## Prepare a clean motion plate

```sh
python engines/animation/sheets.py prepare out/knight/design/000.png --key magenta --background magenta --out out/knight/start.png
python engines/animation/sheets.py prepare out/bird/design/000.png --key magenta --background magenta --out out/bird/start.png
python engines/animation/sheets.py prepare my-cutout.png --key alpha --fill 0.68 --size 1024x832 --out out/custom/start.png
```

`prepare` removes the chosen key, fits visible pixels uniformly inside a centered box and composites over a pure key. The default 1024×832 plate matches a 512×416 video with a .73 maximum occupancy on either axis. Use more margin for swinging swords, jumps and long tails. Input alpha requires `--key alpha`. Magenta is useful for green characters. Keep the background, motion prompt and final packer's key consistent.

Independent auto-fitting can enlarge a crouching pose. When matching endpoints, choose one scale at design time, tune `--fill` per pose, or composite the sprites on identical canvases manually. For exact fixed positioning simply pass already-prepared, opaque PNGs to `animate`. Check them side-by-side at half size. A well-formed key plate has no detached dirt, edge touches, painted shadow or missing holes.

## Build or change the ComfyUI image graph

The [template](../../engines/animation/workflows/klein.json) is **API prompt JSON**. It is a mapping of node IDs to `class_type` and `inputs`. A link such as `["guide",0]` refers to an output slot. For visual editing in ComfyUI build the following connections and export in API format. Keep a UI layout in a separate file if needed.

1. Load the Klein 4B diffusion model with `UNETLoader`, Qwen 3 4B in `CLIPLoader` with type `flux2`, and `flux2-vae` in `VAELoader`.
2. Apply `LoraLoaderModelOnly` to the model. Encode the complete prompt using `CLIPTextEncode`. Feed that conditioning to `ConditioningZeroOut` for the negative branch.
3. For reference editing, `LoadImage → VAEEncode` with the same VAE. Send the latent to two **distinct** `ReferenceLatent` nodes. One wraps the positive and the other wraps the zeroed negative. Connect both to `CFGGuider` with CFG 1 and the adapted model. The CLI inserts these nodes for `--reference`. Compare the [wizard graph](../../engines/animation/workflows/klein-reference.json) with the knight master.
4. Give `EmptyFlux2LatentImage` and `Flux2Scheduler` identical width and height (multiples of 16). Use batch 1, four steps, `RandomNoise` with the chosen seed and `KSamplerSelect` Euler.
5. Feed noise, guider, sampler, sigmas and empty latent to `SamplerCustomAdvanced`. Decode output 0 with `VAEDecode` and use `PreviewImage` named `out`. Keep the node IDs expected by `forge.py` when modifying a template.

Use `--dry-run` to write a concrete graph without contacting a server. Dry-run image fields contain local basenames. For manual submission put those PNGs under the server input directory or patch the fields with uploaded names. See [the API protocol](MOTION.md#api-protocol).


## Recreate the action references

The [pose manifest](../../engines/animation/poses.json) records the reference character, selected seeds and prompts for Klein. Each reference name is a PNG under `docs/images/animation`. Use the same concept workflow with `--reference`, `--seed` and `--prompt`. The supplied plates let you go directly to [Wan](MOTION.md) without recreating the artwork.

For example, from PowerShell with the client Python in `$py`, generate the goblin with a wrench.

```powershell
$poses = Get-Content engines/animation/poses.json -Raw -Encoding UTF8 | ConvertFrom-Json
$pose = $poses.'goblin-combat'
& $py engines/animation/forge.py concept --reference docs/images/animation/goblin.png --seed $pose.seed --prompt $pose.prompt --out out/goblin/master
& $py engines/animation/sheets.py prepare out/goblin/master/000.png --fill $pose.fill --size 512x416 --key magenta --background magenta --out out/goblin/start.png
```

For other combat poses and the lion stride, apply the same procedure with the matching reference and fill. The Ent and lion combat entries use the original masters directly. Check that the weapon clears the face and has room to swing.

For fallen poses, key magenta, crop to alpha and scale proportionally inside a box of the recorded width and 240 pixels high. Center the result horizontally. Set its bottom edge at the recorded floor in pixels from the top of the cell. Combine the first four characters in reading order on magenta using 384 by 336 cells. Keep the lion on its own 512 by 416 canvas. Compare with [the fallen party](../images/animation/party-down.png) and [the resting lion](../images/animation/lion-down.png) before rendering.
