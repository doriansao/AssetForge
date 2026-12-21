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

## Gameplay motion

Use Wan 2.2 image-to-video to generate consecutive sprites for walks, runs, punches and kicks. Independently generated poses often change proportions and skip the weight transfer between feet. Begin with one side view and a fixed camera. Leave room for the full reach of a glove or boot. Keep trails, sparks and shadows in the game.

For a walk, ask for two strides in place with heel strike, weight transfer, passing knees and toe push-off. Choose the range from a foot contact up to, but excluding, the next equivalent contact of **that same foot**. Check the opposite foot halfway through. Try `--align feet` on grounded walks. Use `--align fixed` when both feet leave the ground during a run. Watch the belt line for sideways drift. In the engine, advance one cycle per stride length travelled in world coordinates. Scrub against a floor grid and tune the length until the planted boot stays put. Play the sequence backwards for a backstep if the character keeps facing the opponent.

For a beat 'em up, generate each attack from guard to guard as its own one-shot. Try this pilot with a prepared, right-facing boxer on magenta.

```sh
python engines/animation/forge.py animate out/boxer/start.png --size 512x416 --frames 25 --seed 742 --prompt "Side view. From guard the boxer twists, punches straight to the right at shoulder height, then retracts to guard. Feet planted, fixed camera, full body, solid magenta background." --out out/boxer/punch/take01
python engines/animation/sheets.py contact out/boxer/punch/take01 --out out/boxer/punch/check01.png
python engines/animation/sheets.py pack out/boxer/punch/take01 --start 0 --stop 13 --key magenta --parts largest --align feet --cell 288x256 --padding 6 --columns 5 --fps 36 --out out/boxer/punch/sheet01
```

Review the contact sheet before using the example cut. A boxer pilot hit full reach on source frame 6 and began a second jab on frame 13, so the first punch used frames 0–12. Inspect the return to guard and the transition into the next attack. If the motion misses its target, try a prepared extension pose with `--end` and generate the recovery separately. Anchor the sheet to the stance in the first frame. Centering on the widest silhouette can shift the support foot.

Use the JSON source indices to map the chosen contact to the packed frame. Set independent wind-up and recovery durations. Trigger hit detection on active frames, then apply damage, reaction, flash and sound together on confirmed contact. Preview at game speed and in slow motion against an opponent in both directions.

## Guide a whole action with key poses

Use `guided.py` for a wind-up, impact and recovery that must pass through specific artwork. Prepare separate opaque PNGs with identical framing, dimensions divisible by 16, one key color and enough reach. Save the following as `out/boxer/keys.json` beside the plates.

```json
{
  "seed": 1090,
  "poses": [
    {"image": "guard.png"},
    {"image": "strike.png", "steps": 8, "prompt": "The boxer lunges and punches right. Fixed side view, solid magenta."},
    {"image": "guard.png", "steps": 8, "prompt": "Retract the glove and settle into guard. Fixed side view, solid magenta."}
  ]
}
```

```sh
python engines/animation/guided.py out/boxer/keys.json --dry-run --out out/boxer/plan
python engines/animation/guided.py out/boxer/keys.json --out out/boxer/take
python engines/animation/sheets.py contact out/boxer/take/frames --out out/boxer/poses.png
python engines/animation/sheets.py pack out/boxer/take/frames --out out/boxer/atlas --key magenta --parts largest --align feet --fps 40
```

Each `steps` value counts **frame intervals** and must be a positive multiple of four. Each segment uses the next seed and keeps its raw Wan renders, graph and job ID. The assembled sequence uses the original plates exactly once at each boundary. The example has 17 frames and key indices 0, 8 and 16 in `timeline.json`. Check the adjacent generated frames for snaps. An exact endpoint cannot guarantee a clean approach to it. Review the [contact track](QA.md#contact-editor-and-automated-review) before integration.

## Direct a transition between poses

![The knight moving into guard](../images/animation/knight-guard.gif)

The knight leans forward into a guard. [Download the guard sheet](../images/animation/guard/sheet.png) and [its frame data](../images/animation/guard/sheet.json). Use both endpoints for this one-shot clip.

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

## Lion walk

Use the [standing lion](../images/animation/lion-green.png) at both ends of a 37-frame Wan take. Keep the camera fixed and the animal centered. Review the full take before selecting a stride.

```sh
python engines/animation/sheets.py prepare docs/images/animation/lion.png --size 512x416 --key magenta --background green --fill 0.76 --out out/lion/standing.png
python engines/animation/forge.py animate out/lion/standing.png --recipe prowl --out out/lion/walk
python engines/animation/sheets.py pack out/lion/walk --key green --parts largest --start 14 --stop 32 --loop --out out/lion/stride
```

The published loop plays source frames 14 through 31 at 16 fps. Check both sets of paws at the crossings, then watch the transition back to the first frame. Choose fresh contacts for a different take.

## Combat poses

Keep punches and kicks free of baked-in arcs and afterimages. For a sword, make the guard and tip visible through the moving frames so the [Godot attack effect](ATTACK_FX.md) can trace them. Give the wrist, blade and intended contact point enough room inside each cell.

Each published attack is its own performance. The knight raises a longsword before the downswing on frame 11. The wizard channels a ring of light through the crystal. The goblin handles a large wrench. The Ent swings both arms down and the lion leans forward with its jaws open. Inspect the silhouette at full extension so the tool, arms and paws remain inside the frame. These weapons belong to the attack plates only.

| Character | Starting plate | Recipe |
| --- | --- | --- |
| knight | [knight-combat.png](../images/animation/knight-combat.png) | cleave |
| wizard | [wizard-combat.png](../images/animation/wizard-combat.png) | invoke |
| goblin | [goblin-combat.png](../images/animation/goblin-combat.png) | wrench |
| ent | [ent-combat.png](../images/animation/ent-combat.png) | smash |
| lion | [lion-combat.png](../images/animation/lion-combat.png) | maul |

```sh
python engines/animation/forge.py animate docs/images/animation/goblin-combat.png --recipe wrench --out out/goblin/attack
python engines/animation/sheets.py contact out/goblin/attack --out out/goblin/review.png
python engines/animation/sheets.py pack out/goblin/attack --key magenta --parts largest --out out/goblin/strike
```

Substitute each row's starting plate, recipe and output paths. Use all 25 frames and play once. The earlier `attack` grid recipe remains available for existing callers. Use the five solo recipes above to reproduce the gallery. Review the weapon arc before placing game events. An engine must spawn any projectile and manage hit detection separately.

## Idle, damage, death and victory

| State | Four heroes on party.png | Lion on lion-start.png | Export and playback |
| --- | --- | --- | --- |
| Idle | rest | breathe | Stop before frame 24 and loop |
| Damage | hurt | flinch | Heroes 1–17 and lion 1–17, play once |
| Death | fall with party-down.png | collapse with lion-down.png | Hold frame 24 |
| Victory | cheer | roar | Stop before frame 24 and loop |

For upright idle poses, direct small movements in the costume and face. Keep the gaze level and the feet planted. The gallery starts the knight, wizard, goblin and Ent at frames 0, 6, 13 and 18 respectively. The sheets preserve the original order.

The first four characters share a 768 by 672 plate. The lion needs a separate 512 by 416 plate for body length and tail clearance. Keep the two render outputs separate. Use `--grid 2x2` only for the heroes. Their folders are subject-0 knight, subject-1 wizard, subject-2 goblin and subject-3 Ent.

```sh
python engines/animation/forge.py animate docs/images/animation/party.png --recipe rest --out out/team/rest
python engines/animation/sheets.py pack out/team/rest --key magenta --parts largest --grid 2x2 --stop 24 --loop --out out/team/idles
python engines/animation/forge.py animate docs/images/animation/lion-start.png --recipe flinch --out out/lion/flinch
python engines/animation/sheets.py pack out/lion/flinch --start 1 --stop 18 --key magenta --parts largest --out out/lion/damage
```

For death, the second plate gives each character a final resting position. Align its bottom to the same floor as the first plate. Keep the character order fixed across both grids. Hold the last frame instead of returning to idle.

```sh
python engines/animation/forge.py animate docs/images/animation/party.png --end docs/images/animation/party-down.png --recipe fall --out out/team/fall
python engines/animation/sheets.py pack out/team/fall --key magenta --parts largest --grid 2x2 --out out/team/death
python engines/animation/forge.py animate docs/images/animation/lion-start.png --end docs/images/animation/lion-down.png --recipe collapse --out out/lion/fall
python engines/animation/sheets.py pack out/lion/fall --key magenta --parts largest --out out/lion/death
```


## Action library

[actions.json](../../engines/animation/actions.json) contains prompts, seeds, endpoints, sizes and lengths. Endpoint names correspond to `docs/images/animation/<name>.png`. The positional argument supplies the start. Supply `--end` only when the second pose differs. The default recipe is `walk`. Only march, rest, hurt, fall, attack and cheer use 768×672 grids. All other presets use one character at 512×416.

| Recipe | Start → end | Seed | Frames | Suggested registration |
| --- | --- | ---: | ---: | --- |
| walk | knight-start → same | 714 | 33 | Feet, 10–25, loop |
| cleave | knight-combat → same | 9071 | 25 | keep all, play once |
| invoke | wizard-combat → same | 9072 | 25 | keep all, play once |
| smash | ent-combat → same | 9074 | 25 | keep all, play once |
| maul | lion-combat → same | 9075 | 25 | keep all, play once |
| prowl | lion-green → same | 607 | 37 | 14–31, loop |
| rest | party → same | 9632 | 25 | Split 2x2, 0–23, loop |
| hurt | party → same | 9164 | 25 | Split 2x2, 1–17, play once |
| fall | party → party-down | 9102 | 25 | Split 2x2, keep all, play once |
| breathe | lion-start → same | 9103 | 25 | 0–23, loop |
| flinch | lion-start → same | 9140 | 25 | 1–17, play once |
| collapse | lion-start → lion-down | 9105 | 25 | keep all, play once |
| roar | lion-start → same | 9106 | 25 | 0–23, loop |
| wrench | goblin-combat → same | 9290 | 25 | keep all, play once |
| attack | party → same | 742 | 25 | Feet, split grid, play once |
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
