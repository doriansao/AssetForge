# Direct a Wan 2.2 take

[Setup](INSTALL.md) · [Design](STUDIO.md) · [Export](EXPORT.md) · [QA](QA.md)

## Reproduce the walk

The included `bell-start.png` is the approved, already staged production plate. It lets you test motion independently of the concept generator. For a new design substitute the prepared PNG from [the design guide](STUDIO.md).

```sh
python engines/animation/forge.py doctor --group motion
python engines/animation/forge.py animate docs/images/animation/bell-start.png --recipe walk --dry-run --out out/bell/plan
python engines/animation/forge.py animate docs/images/animation/bell-start.png --recipe walk --out out/bell/take
python engines/animation/sheets.py contact out/bell/take --out out/bell/contact.png
python engines/animation/sheets.py pack out/bell/take --start 12 --stop 30 --loop --colors 24 --out out/bell/walk
```

The reference take uses seed 610, 512×416 and 37 decoded frames. The same reference enters the start and end conditioning ports. An endpoint constraint alone does not guarantee a walk cycle. The example keeps source frames **12–29 inclusive**, one full stride in order. The default export uses 16 fps for preview. Decide playback from ground speed and contact timing in the game.

The included CPU fixture `docs/images/animation/input` contains that selected 18-frame range **renumbered to 0–17**. Do not trim the fixture again. The example sheet metadata records the original take indices.

### Direct another character

To follow the fox example, first run `python engines/animation/sheets.py prepare out/fox/designs/1200/000.png --out out/fox/start.png`, substituting the approved seed. The default walk prompt describes a cow. Replace the full text for other species. Keep the camera fixed and describe the parts in motion rather than moving the camera through a landscape.

```sh
python engines/animation/forge.py animate out/fox/start.png --frames 37 --seed 611 --prompt "One right-facing red fox courier walks in place, constant scale, orthographic side view. Two relaxed strides, four paws alternate contact and swing, planted paws slide backward on a flat baseline. One tail sways, blue satchel bobs, head steady. No camera motion or zoom. Entire body stays centered. Solid lime green background." --out out/fox/walk-611
```

Do not feed the 512×512 concept directly to a 512×416 motion take. Use `prepare`, or explicitly pick a matching video aspect. Video dimensions must be multiples of 16. Use lengths `4n+1` such as 17, 21, 25 or 37. The CLI enforces these constraints.

## Direct a transition

Use an approved start and a different end. One-shot acting preserves both ends. The demo plates have four characters in fixed reading order, with no gutters or labels.

| Start | End |
| --- | --- |
| ![Four braced poses](../images/animation/brace.png) | ![Four frightened poses](../images/animation/panic.png) |

```sh
python engines/animation/forge.py animate docs/images/animation/brace.png --end docs/images/animation/panic.png --recipe snatch --out out/herd/snatch
python engines/animation/sheets.py contact out/herd/snatch --out out/herd/snatch-check.png
python engines/animation/sheets.py pack out/herd/snatch --grid 2x2 --align fixed --parts largest --fps 24 --out out/herd/strips
```

Expect 17 images and four output folders in row-major order. The grid shares one inference, but the characters can bleed into another cell. Preview each slot and prefer a dedicated take for important or complex movements. Use `--parts largest` only for a connected character.

For a new cast, prepare individual 384×336 plates with matching backgrounds. Pass the four start plates to the grid command, then repeat in the **same order** for the end poses.

```sh
python engines/animation/sheets.py grid a.png b.png c.png d.png --out out/cast/start.png
```

For a custom one-character clip specify both poses, the actual dimensions and a complete prompt. Recipe defaults apply unless overridden.

```sh
python engines/animation/forge.py animate out/fox/start.png --end out/fox/brace.png --frames 17 --size 512x416 --seed 731 --prompt "Single right-facing fox notices danger. Ears perk up, shoulders sink, paws brace, tail stiffens. One short sharp movement, no camera motion. Hold the final pose. Keep the outfit and anatomy. Flat green screen." --out out/fox/alert
```

## Action library

[actions.json](../../engines/animation/actions.json) contains the actual prompts, seeds, endpoints, sizes and lengths. Each endpoint name refers to `docs/images/animation/<name>.png`. Supply the start as a positional path. Supply `--end` only when the end name differs. `--recipe` selects settings, never silently selects your source files. Without `--recipe` the default is walk.

| Recipe | Start → end | Seed | Generated | Suggested cut and registration |
| --- | --- | ---: | ---: | --- |
| walk | bell-start → same | 610 | 37 | Review stride, feet, loop |
| snooze | base → nap | 713 | 21 | Keep all, reverse to wake |
| alert | base → brace | 977 | 17 | Keep all, feet |
| snatch | brace → panic | 642 | 17 | Keep all, fixed |
| struggle | panic → same | 501 | 25 | 0–23, fixed, loop |
| crash | panic → splat | 716 | 17 | Keep all, fixed, mark ground contact |
| recover | splat → base | 802 | 21 | Keep all, feet |
| dash | dash → same | 811 | 25 | Review 0–23, feet, loop |
| hop | hop → same | 2214 | 21 | Keep the arc, fixed, one shot |

Walk is one character at 512×416. Hop is one at 416×416. All other defaults are 768×672, two columns by two rows. Replace herd-specific prompts and dimensions for your own cast. `--prompt` replaces, rather than appends to, recipe text. A useful performance sequence is alert → snatch → repeated struggle → crash → recover. Keep world-space lifting and gravity in the game if your take was directed in place.

```sh
python engines/animation/forge.py animate docs/images/animation/panic.png --recipe struggle --out out/herd/air
python engines/animation/sheets.py pack out/herd/air --grid 2x2 --align fixed --stop 24 --fps 24 --loop --out out/herd/air-loop
```

### Historical walk selections

The gallery uses Bell M6, ram S3, pig P6 and duck D2. Their individual walk takes used seed 610. The cuts are [12,30), [14,32), [12,31) and [13,31) respectively. Only the Bell walk input and trimmed take are bundled for the individual walk regression. The ram, pig and duck walk GIF panels use previously approved renders. All four action poses are included for the grid recipes.

## Rebuild the motion graph

Start from [wan-loop.json](../../engines/animation/workflows/wan-loop.json) or [wan-action.json](../../engines/animation/workflows/wan-action.json). Both are API graphs, with links encoded as `[node_id, slot]`. The two-pose template contains the snatch direction and expects uploaded start and end plates. See also the [official Wan 2.2 examples](https://docs.comfy.org/tutorials/video/wan/wan2_2).

1. Add `LoadImage` for the first image. Connect it to both image ports for a loop or add a second loader for the last pose.
2. Use `CLIPLoader` with UMT5 XXL FP8, type `wan`, then a positive and negative `CLIPTextEncode`. The default negative text is empty. Load `wan_2.1_vae` with `VAELoader`.
3. Feed both conditioning streams, VAE and images to `WanFirstLastFrameToVideo`. Set dimensions, length and batch 1. Outputs 0 and 1 drive positive and negative conditioning on both samplers. Output 2 is the initial latent.
4. Create two parallel model branches. For each use `UNETLoader → LoraLoaderModelOnly → ModelSamplingSD3`. Pair each I2V expert with its matching high- or low-noise LightX2V four-step adapter at strength 1.0. Both shifts are 5.0. The image style LoRA is absent here.
5. Chain two `KSamplerAdvanced` nodes with the same seed, Euler sampler, simple schedule, four total steps and CFG 1. High adds noise and runs 0 → 2, returning leftover noise. Low receives high's **latent output**, adds no noise, runs 2 → 4 and returns the denoised result. Never decode between branches. Four is the total step budget across both samplers.
6. Send low output 0 to `VAEDecode` with the Wan VAE. Send the decoded image batch to `PreviewImage` with ID `out`. Each batch member is downloaded losslessly. Keep frame order. No MP4 or video plugin is required.

## API protocol

`forge.py` uses `COMFY_URL` or loopback port 8188. Reimplementations can follow these steps.

1. GET `/system_stats` and `/object_info`. Check the actual node classes and filename choices. For a new input POST multipart `image`, `type=input` and `subfolder=assetforge` to `/upload/image`. Use the server-returned subfolder and name, including any suffix, in LoadImage. Hash-based names avoid filename collisions.
2. POST `{"prompt": <graph>}` to `/prompt`. Use the graph object itself in `workflow.json`, not a double-encoded string or a frontend canvas export. Record `prompt_id` with the exact graph.
3. Poll `/history/<prompt_id>`. Empty history means pending. Read execution errors from the status messages. On success read `outputs.out.images` in order. GET `/view` with each image's filename, subfolder and type. Verify expected count and dimensions before packing.
4. Temporary previews live on the server. Save them before restart. On a client timeout, keep the server running and call `python engines/animation/forge.py fetch out/bell/take` with the same URL. This rewrites the numbered files from that job. It does not submit new work. A cleared history or discarded temporary output requires a new take.
