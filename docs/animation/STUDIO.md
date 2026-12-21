# Design the master and key poses

[Setup](INSTALL.md) · [Motion](MOTION.md) · [Export](EXPORT.md) · [QA](QA.md)

The examples assume the AssetForge root and a client environment with `python` on PATH. In PowerShell you can use `& $py` as described in setup. Use a fresh output directory for each take.

## First render

```sh
python engines/animation/forge.py doctor --group concept
python engines/animation/forge.py concept --out out/bell/design
```

The default recreates the **M6** brief and seed 72646. The output is `000.png` plus the submitted `workflow.json` and `job.json`. Review it before spending GPU time on motion. The sample in the repo was rendered using this command. A different device or ComfyUI build can change the pixels.

| Bell master | Reference-guided ram |
| --- | --- |
| ![Bell on a key plate](../images/animation/bell.png) | ![Matching ram on a key plate](../images/animation/ram.png) |

The green is intentional. The model may return yellow-green, edge noise or off-color shadows. The separate preparation pass normalizes the background.

## New character or art style

Start with a silhouette brief. Identify front/back, visible limbs, face direction, palette, distinctive accessory, camera and ground. Name the few features that must survive at gameplay size. For one design with six seeds, this produces subdirectories `1200` through `1205`. To compare specific art directions, change one description per run while keeping the seed fixed.

```sh
python engines/animation/forge.py concept --count 6 --seed 1200 --prompt "pxlrt, 64x64 pixel art character. One stocky red fox courier in strict side profile facing right. Huge ears, cream muzzle, blue satchel, one white-tipped tail extending left. Standing on four distinct paws. Bold ink outline, flat amber and rust clusters. Full body centered with margin, flat bright lime green background, no shadow, no writing." --out out/fox/designs
```

`--prompt` replaces the entire default prompt. Include the LoRA trigger. Keep each concept on a separate canvas. One prompt asking for unrelated characters in a lineup often changes the camera angle, anatomy and visual weight. Generate one hero, then use it as a style reference for the cast.

```sh
python engines/animation/forge.py concept --reference docs/images/animation/bell.png --seed 73906 --prompt "pxlrt, 64x64 pixel art character. Replace the entire cow with a stocky cream wool ram with a chocolate face, one large spiral golden horn, smug raised eyebrow. Short wool bobtail and four separate dark hooves. Keep the reference pixel art style, dark outline, expressive eye design, cel shading, red collar and small gold bell. One animal only, strict side view facing RIGHT, one eye visible. Standing, full body centered with margin. Solid bright lime green background, no ground shadow or text." --out out/ram/design
```

For a second **pose of the same character**, describe the acting change and keep the identity locks. For an endpoint, pay attention to foot height, headroom, facing, and whether the last frame can transition to the next action.

```sh
python engines/animation/forge.py concept --reference docs/images/animation/bell.png --seed 4401 --count 3 --prompt "pxlrt, redraw this exact Holstein cow bracing for a sudden upward pull. Lower the torso, bend all four legs, ears back, nervous wide eye, clenched teeth. Preserve black patch layout, red collar, gold bell, four hooves, tail and strict right-facing profile. One whole cow centered with margin, uniform bright green screen, no ground shadow." --out out/bell/brace
```

For buildings and props replace anatomy constraints with structural ones. For example, lock door position, roof pitch, light sources and stone base. To animate a lamp, give Wan two otherwise identical plates and request localized illumination. For weapon mounts or other rigid mechanics export separate layers and pivots so the engine can aim them. A generated video does not supply joint transforms, camera depth, collision geometry or reliable attachment coordinates.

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
python engines/animation/sheets.py prepare out/bell/design/000.png --out out/bell/start.png
python engines/animation/sheets.py prepare out/bird/design/000.png --key magenta --background magenta --out out/bird/start.png
python engines/animation/sheets.py prepare my-cutout.png --key alpha --fill 0.68 --size 1024x832 --out out/custom/start.png
```

`prepare` removes the chosen key, fits visible pixels uniformly inside a centered box and composites over a pure key. The default 1024×832 plate matches a 512×416 video with a .73 maximum occupancy on either axis. Use more margin for swinging swords, jumps and long tails. Input alpha requires `--key alpha`. Magenta is useful for green characters. Keep the background, motion prompt and final packer's key consistent.

Independent auto-fitting can enlarge a crouching pose. When matching endpoints, choose one scale at design time, tune `--fill` per pose, or composite the sprites on identical canvases manually. For exact fixed positioning simply pass already-prepared, opaque PNGs to `animate`. Check them side-by-side at half size. A well-formed key plate has no detached dirt, edge touches, painted shadow or missing holes.

## Build or change the ComfyUI image graph

The [template](../../engines/animation/workflows/klein.json) is **API prompt JSON**. It is a mapping of node IDs to `class_type` and `inputs`. A link such as `["guide",0]` refers to an output slot. For visual editing in ComfyUI build the following connections and export in API format. Keep a UI layout in a separate file if needed.

1. Load the Klein 4B diffusion model with `UNETLoader`, Qwen 3 4B in `CLIPLoader` with type `flux2`, and `flux2-vae` in `VAELoader`.
2. Apply `LoraLoaderModelOnly` to the model. Encode the complete prompt using `CLIPTextEncode`. Feed that conditioning to `ConditioningZeroOut` for the negative branch.
3. For reference editing, `LoadImage → VAEEncode` with the same VAE. Send the latent to two **distinct** `ReferenceLatent` nodes. One wraps the positive and the other wraps the zeroed negative. Connect both to `CFGGuider` with CFG 1 and the adapted model. The CLI inserts these nodes for `--reference`. Compare the [complete ram graph](../../engines/animation/workflows/klein-reference.json) with the plain master.
4. Give `EmptyFlux2LatentImage` and `Flux2Scheduler` identical width and height (multiples of 16). Use batch 1, four steps, `RandomNoise` with the chosen seed and `KSamplerSelect` Euler.
5. Feed noise, guider, sampler, sigmas and empty latent to `SamplerCustomAdvanced`. Decode output 0 with `VAEDecode` and use `PreviewImage` named `out`. Keep the node IDs expected by `forge.py` when modifying a template.

Use `--dry-run` to write a concrete graph without contacting a server. Dry-run image fields contain local basenames. For manual submission put those PNGs under the server input directory or patch the fields with uploaded names. See [the API protocol](MOTION.md#api-protocol).
