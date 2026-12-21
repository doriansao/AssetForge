# Animate the fantasy party with Wan 2.2

[Setup](INSTALL.md) · [Design](STUDIO.md) · [Export](EXPORT.md) · [QA](QA.md)

## Reproduce the knight walk

The included `knight-start.png` is ready for motion. To stage your own version, use `python engines/animation/sheets.py prepare docs/images/animation/knight.png --key magenta --background magenta --out out/knight/start.png`. Use a fresh output path for each run.

```sh
python engines/animation/forge.py doctor --group motion
python engines/animation/forge.py animate docs/images/animation/knight-start.png --recipe walk --dry-run --out out/knight/plan
python engines/animation/forge.py animate docs/images/animation/knight-start.png --recipe walk --out out/knight/take
python engines/animation/sheets.py contact out/knight/take --out out/knight/contact.png
python engines/animation/sheets.py pack out/knight/take --key magenta --parts largest --start 10 --stop 26 --loop --colors 24 --out out/knight/walk
```

Seed 714, 512×416, 33 frames. The same image enters both conditioning ports. Find two equivalent boot contacts and compare arm swing, cape and plume. The published walk keeps **10–25 inclusive**, one stride. Inspect your take before applying this cut. The CPU fixture `docs/images/animation/input` is this selection renumbered 0–15. Do not trim it again. The published sheet JSON records the original indices.

## Direct a transition between poses

The knight leans forward into a guard. Use both endpoints for this one-shot clip.

| Standing | Guard |
| --- | --- |
| ![Idle knight](../images/animation/knight-start.png) | ![Guard pose](../images/animation/guard.png) |

```sh
python engines/animation/forge.py animate docs/images/animation/knight-start.png --end docs/images/animation/guard.png --recipe brace --out out/knight/brace
python engines/animation/sheets.py pack out/knight/brace --key magenta --parts largest --fps 16 --out out/knight/guard-sheet
```

Preview the final frame beside the first frame of `recover`. For a locked foot pivot, check the lowest boot against your guide. Preserve the ground plane even when a cape flares. The default packer always keys green unless you specify `--key magenta`.

## Four characters in one take

[The staged party](../images/animation/party.png) places the knight, wizard, goblin and Ent in reading order. The characters were designed individually. Only the performance uses a grid. These commands rebuild the board from the selected masters.

```sh
python engines/animation/sheets.py prepare docs/images/animation/knight.png --size 384x336 --fill 0.77 --key magenta --background magenta --out out/team/knight.png
python engines/animation/sheets.py prepare docs/images/animation/wizard.png --size 384x336 --fill 0.77 --key magenta --background magenta --out out/team/wizard.png
python engines/animation/sheets.py prepare docs/images/animation/goblin.png --size 384x336 --fill 0.67 --key magenta --background magenta --out out/team/goblin.png
python engines/animation/sheets.py prepare docs/images/animation/ent.png --size 384x336 --fill 0.81 --key magenta --background magenta --out out/team/ent.png
python engines/animation/sheets.py grid out/team/knight.png out/team/wizard.png out/team/goblin.png out/team/ent.png --out out/team/party.png
```

For a victory cheer run the following. The last frame returns to the reference, so the example skips it.

```sh
python engines/animation/forge.py animate docs/images/animation/party.png --recipe cheer --out out/team/cheer
python engines/animation/sheets.py contact out/team/cheer --out out/team/cheer-check.png
python engines/animation/sheets.py pack out/team/cheer --key magenta --grid 2x2 --parts largest --stop 24 --loop --out out/team/victory
```

The result has four independent folders `subject-0` through `subject-3`. Inspect the hands and orb. Use `--parts largest` only for a connected character. Detached spells and other effects may need `--parts all` or their own layer. If using a second board for new endpoint poses, use exactly the same slots, facing, scale and framing.

### Walk gallery selections

The group take had a visible jump in the wizard's orb at the selected group seam. The gallery uses solo knight and wizard renders together with the goblin and Ent from the group march. It synchronizes the different loop lengths for presentation. The actual sheets keep every selected frame in order.

```sh
python engines/animation/forge.py animate docs/images/animation/party.png --recipe march --out out/team/march
python engines/animation/sheets.py pack out/team/march --grid 2x2 --key magenta --parts largest --start 8 --stop 23 --loop --out out/team/walks
python engines/animation/forge.py animate docs/images/animation/wizard-start.png --recipe wizard --out out/wizard/walk
python engines/animation/sheets.py pack out/wizard/walk --key magenta --parts largest --start 13 --stop 31 --loop --out out/wizard/stride
```

## Animate a lion and direct attacks

The lion uses the knight as a style reference. Its longer silhouette needs clearance at both the tail and the muzzle. Use the included lion-start.png to skip preparation, or rebuild it with the first command.

```sh
python engines/animation/sheets.py prepare docs/images/animation/lion.png --key magenta --background magenta --size 512x416 --fill 0.72 --out out/lion/start.png
python engines/animation/forge.py animate docs/images/animation/lion-start.png --recipe prowl --out out/lion/walk
python engines/animation/sheets.py pack out/lion/walk --key magenta --parts largest --start 10 --stop 28 --loop --out out/lion/stride
python engines/animation/forge.py animate docs/images/animation/lion-start.png --recipe maul --out out/lion/attack
python engines/animation/sheets.py pack out/lion/attack --key magenta --parts largest --out out/lion/strike
```

For the humanoids use the same four approved starting poses as the victory animation. Each quadrant is one independent fighter. Keep the sprites separate when you import the resulting sheets.

```sh
python engines/animation/forge.py animate docs/images/animation/party.png --recipe attack --out out/team/attack
python engines/animation/sheets.py contact out/team/attack --out out/team/attack-review.png
python engines/animation/sheets.py pack out/team/attack --grid 2x2 --key magenta --parts largest --out out/team/strikes
```

In reading order the export folders subject-0 through subject-3 contain the knight, wizard, goblin and Ent. Keep the recovery frame on one-shot attacks. Both endpoints show the ready pose. Play the animation once at 16 fps and return control to the character state machine. Scrub the exported frames to choose the moment of impact. Add projectiles, damage and collision in the game. A visible fist or orb alone does not trigger an event.

## Action library

[actions.json](../../engines/animation/actions.json) contains prompts, seeds, endpoints, sizes and lengths. Endpoint names correspond to `docs/images/animation/<name>.png`. The positional argument supplies the start. Supply `--end` only when the second pose differs. The default recipe is `walk`. Only march, attack and cheer use 768×672 grids. All other presets use one character at 512×416.

| Recipe | Start → end | Seed | Frames | Suggested registration |
| --- | --- | ---: | ---: | --- |
| walk | knight-start → same | 714 | 33 | Feet, 10–25, loop |
| prowl | lion-start → same | 718 | 37 | Feet, 10–27, loop |
| attack | party → same | 742 | 25 | Feet, split grid, play once |
| maul | lion-start → same | 753 | 25 | Feet, play once |
| wizard | wizard-start → same | 811 | 37 | Feet, 13–30, loop |
| march | party → same | 610 | 37 | Feet, review each stride separately |
| cheer | party → same | 501 | 25 | Feet, 0–23, victory |
| brace | knight-start → guard | 642 | 17 | Feet, keep all |
| recover | guard → knight-start | 802 | 21 | Feet, keep all |
| idle | knight-start → same | 713 | 25 | Feet, exclude duplicate endpoint |
| dash | knight-start → same | 811 | 25 | Feet, review stride |
| hop | knight-start → same | 2214 | 21 | Fixed, preserve vertical arc |
| cast | wizard-start → same | 977 | 25 | Feet, inspect orb continuity |

## Direct a custom action

Use opaque plates with the same aspect ratio as the video. Pick multiples of 16 for dimensions and lengths of `4n+1` such as 17, 21, 25 or 37. `--prompt` replaces all recipe text. Specify anatomy, movement, camera and background. Match the key used in your plates.

```sh
python engines/animation/forge.py animate docs/images/animation/wizard-start.png --frames 25 --seed 980 --prompt "One blue wizard in right profile, tipping his hat in a deep theatrical bow, keeping his glowing orb steady. Return to the original stance. Stationary boots, locked camera, full body centered with margins, solid magenta background." --out out/wizard/bow
```

## Rebuild the motion graph

Start from [wan-loop.json](../../engines/animation/workflows/wan-loop.json) or [wan-action.json](../../engines/animation/workflows/wan-action.json). Both are API graphs, with links encoded as `[node_id, slot]`. The two-pose template contains the guard direction and expects uploaded start and end plates. See also the [official Wan 2.2 examples](https://docs.comfy.org/tutorials/video/wan/wan2_2).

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
4. Temporary previews live on the server. Save them before restart. On a client timeout, keep the server running and call `python engines/animation/forge.py fetch out/knight/take` with the same URL. This rewrites the numbered files from that job. It does not submit new work. A cleared history or discarded temporary output requires a new take.
