# From sprite atlas to a scored Godot replay

Run from the AssetForge root. Start with the [video check](INSTALL.md#video-check). The PowerShell examples use Python 3.12 in `.cache/sprites` with `requirements-video.txt`. Only MusicGen and AudioGen need the separate AudioCraft environment. The procedural scores and WAV timeline run on CPU.

## Arcade reference settings

The four replays use a 540 × 960 Godot viewport with nearest filtering and the compatibility renderer. Record 1,800 frames at 60 fps and scale by two to 1080 × 1920. The capture wrapper uses H.264, CRF 16, BT.709 and AAC at 256 kb/s. Use a fixed simulation clock and export cues from the same simulation. The full setup check builds a small walking-knight project from tracked inputs. The original gameplay projects, bespoke scenes and generated takes live outside Git.

For the portable Windows tools set these variables once per PowerShell session. With system installations use `$godot = "godot"` or the actual executable path instead.

```powershell
$py = ".cache/sprites/Scripts/python.exe"
$bin = (Resolve-Path .cache/video-tools).Path
$env:PATH = "$bin;$env:PATH"
$godot = Join-Path $bin "Godot_v4.7.2-stable_win64_console.exe"
$env:ASSETFORGE_GODOT = $godot
```

### Art and motion

For new art follow the [model setup](INSTALL.md#4-model-inventory) first. Check `COMFY_URL` and the active model root. Use the existing server if compatible. Klein 4B with the Minas2025 LoRA at 0.0625, four sampling steps and a 512 × 512 plate was the starting point for individual characters. Use Wan 2.2 I2V high/low FP8 with both LightX2V LoRAs and the Wan 2.1 VAE for full-body motion. Draw backgrounds separately. Avoid a key hue that matches the subject.

These are the Warden's reference settings. Review each step before continuing. The original motion take started from an approved cutout. Recreating it from the concept with the current edge cleanup can change the output. A seed alone does not guarantee identical pixels.

```powershell
$take = "out/moonfall/warden/cast/01"
& $py engines/animation/forge.py doctor --group all
$art = "pxlrt, detailed crisp 16-bit arcade pixel art sprite, bold dark outline, vivid cel shaded highlights. A huge ominous gothic floating skeleton king boss, ivory skull with long curved horns, gold crown, dark layered indigo armor, ghostly tattered black robes, glowing turquoise eyes, gigantic iron scythe, full body facing LEFT in profile. Entire subject centered, generous empty margins, isolated on completely flat pure solid magenta #ff00ff background, no shadows on ground, no text, no border."
& $py engines/animation/forge.py concept --size 512x512 --strength 0.0625 --seed 5421 --prompt $art --out "$take/design"
& $py engines/animation/sheets.py prepare "$take/design/000.png" --key sample --threshold 85 --parts largest --background magenta --size 512x480 --fill 0.66 --out "$take/start.png"
$action = "The horned skeletal reaper performs one powerful scythe attack facing LEFT. Wind up by lifting the scythe high above his skull, lean back, then swing it down and forward in a huge arc to the LEFT, ending with the curved blade low near the ground on the left. Crouch and reach forward, then recover into the starting stance. Cloak flows behind. Feet remain planted. Same skeleton, same single long scythe in his right hand, preserve crown and blue armor, pixel art. Full body visible, fixed camera, no pan or zoom, solid flat magenta background throughout, no effects, no light trails."
$motion = @("animate", "$take/start.png", "--end", "$take/start.png", "--size", "512x480", "--frames", "33", "--seed", "8431", "--prompt", $action)
& $py engines/animation/forge.py @motion --out "$take/plan" --dry-run
& $py engines/animation/forge.py @motion --out "$take/wan"
& $py engines/animation/sheets.py contact "$take/wan" --out "$take/check.png"
& $py engines/animation/sheets.py pack "$take/wan" --key magenta --threshold 75 --parts largest --cell 512x480 --align canvas --padding 2 --columns 6 --fps 24 --out "$take/sheet"
```

The reference take kept frames 0–32. The rear foot was at (305, 398), game scale 0.734 and release at frame 14. Measure the new take before reusing those values. Follow [motion QA](QA.md) and [attack effects](ATTACK_FX.md) to mark contact frames and attach blade trails or punch impacts. The atlas rate and the video capture rate serve different purposes.

### Recreate the arcade soundtracks

The [arcade generator](../../engines/audio/scripts/arcade.py) writes an original procedural theme, the requested sound files, editable score and events, a stereo PCM16 mix at 44.1 kHz and markers. Supply a fresh destination. Without `--events` it makes a music-only mix. The Breakwater preset also supplies the complete shooter kit.

| Preset | BPM | Example cues |
| --- | ---: | --- |
| `moonfall` | 96 | step, jump, gem, blade, unlock, roar |
| `voltage` | 144 | swish, punch, kick, block, shatter |
| `reef` | 112 | select, swap, pop, drop, chain |
| `breakwater` | 160 | jet, shot, blast, cannon, pickup, alert, hit |

Rebuild the four reference mixes using the included [event schedules](scores/). Keep their original row order to preserve the mix.

```powershell
foreach ($preset in "moonfall","voltage","reef","breakwater") {
    & $py engines/audio/scripts/arcade.py $preset --events "docs/animation/scores/$preset.json" --out "out/scores/$preset/01"
    if ($LASTEXITCODE) { throw "Score failed for $preset" }
}
```

For your own simulation, create a cue file and rerender the editable score.

```powershell
New-Item -ItemType Directory -Path out/score-demo
'[[12,"step",270,1],[48,"jump",240,0.9],[87,"gem",330,0.7]]' | Set-Content -Encoding ascii out/score-demo/events.json
& $py engines/audio/scripts/arcade.py moonfall --events out/score-demo/events.json --out out/score-demo/take01
& $py engines/audio/scripts/timeline.py out/score-demo/take01/score.json --out out/score-demo/replay.wav
```

Each row contains zero-based frame (0–1799), sound, stage X and gain. Replace the example rows with the game's events. Cue timing and order affect the resulting mix. Use `arcade.py --help` for supported sounds.

## Generate bank angles

Start with one upright, centered, transparent, top-down sprite. Keep the nose toward the top of the image. Leave clearance on both sides. For a keyed master use [pack](EXPORT.md) with `--align center` first.

```powershell
$py = ".cache/sprites/Scripts/python.exe"
& $py engines/animation/banks.py art/jet.png --limit 42 --steps 4 --out out/flight/jet/bank/01
```

This produces nine ordered roll views, the unchanged front view at index four, a PNG atlas, JSON with signed angles in degrees, and GIF previews. The renderer constructs a relief from the silhouette and centerline, rotates the textured volume about its nose-to-tail axis, resolves occlusion and shades exposed sides. Supply `--depth height.png` for a grayscale height map of the same size. Black represents the base and white reaches `--thickness` pixels. The default height is 13.5% of sprite width. It approximates the hidden surfaces. For a full turnaround use a modeled object or additional views. The atlas is indexed by angle. Its GIF sweeps from left to right once.

## Install sprites in Godot

For combat clips, see [attack effects](ATTACK_FX.md) for the optional `--attack-fx impact` and `--attack-fx blade` modes, contact tracks and hit callbacks.

```powershell
& $py engines/animation/godot.py out/flight/jet/bank/01/atlas/sheet.json out/flight/game jet --hit-radius 14 --godot $godot
```

The project must already contain project.godot. Choose an unused resource name. The installer writes atlas.png, frames.tres and sprite.tscn under res://assetforge/jet. It honors frame rectangles, timing, looping and the pixel pivot. It uses nearest filtering. The optional circular Area2D is centered on the pivot in native pixels. Set collision layers and masks in the host game. Omit `--godot` for batch work, then run `godot --headless --path out/flight/game --import` once. Open the resulting scene or instantiate it in GDScript. Ordinary animations autoplay. Bank sets start at the nearest level angle.

```gdscript
var jet = preload("res://assetforge/jet/sprite.tscn").instantiate()
add_child(jet)
var angles = jet.get_meta("angles")
var bank = 0.6  # normalized from -1 to +1
jet.frame = roundi((clampf(bank, -1, 1) + 1) * 0.5 * (angles.size() - 1))
```

## Diagnose and recover optional AudioCraft models

```powershell
py -3.11 engines/audio/scripts/doctor.py
py -3.11 engines/audio/scripts/doctor.py --repair
```

The first command probes the runtime, installed pins, actual imports, CUDA and the two medium model caches. Cache presence checks file names and nonzero sizes only. Missing weights are advisory. The second command requires a system Python 3.11. It creates an absent environment or backs up a recognized 3.11 configuration and repairs a broken launcher in place. It uses pip for missing or incompatible package pins, installing the CUDA group first and AudioCraft with --no-deps last. That step may require network access. It does not download model weights. An incompatible environment is left untouched.

## Edit a score

```powershell
$audio = ".cache/sprites/Scripts/python.exe"
& $audio engines/audio/scripts/timeline.py out/flight/score.json --edit
& $audio engines/audio/scripts/timeline.py out/flight/score.json --out out/flight/mix.wav
```

The Tk editor starts an empty project if the file is absent. Set duration, FPS and BPM, then apply the grid. Add a WAV and double-click cells for gain, source offset, fades, length or position. Enter either a zero-based beat or a start time in seconds. Windows supports Play and Stop. Save writes the editable JSON. Render to a fresh WAV path. Place all referenced files relative to the JSON. The renderer accepts mono or stereo 44.1 kHz PCM and writes stereo PCM16 plus a markers JSON. Silence fills uncovered intervals. The grid follows the specified BPM. Inspect the quiet and noise-like flags by ear before cutting a track.

```json
{
  "duration": 30, "fps": 60, "bpm": 160, "width": 540,
  "clips": [
    {"file":"theme.wav","beat":0,"length":21,"gain":1,"fade_out":1.5},
    {"file":"theme.wav","beat":56,"length":9,"gain":1,"fade_out":0.3}
  ],
  "events": "events.json",
  "sounds": {
    "shot": {"file":"shot.wav","length":0.16,"gain":0.2,"pitch":0.8,"vary":0.05}
  }
}
```

Omit events and sounds for music alone. For synchronized effects, write a JSON array of rows like `[[15,"shot",270,1.0]]` from the simulation. Each row holds zero-based frame number, sound key, horizontal position in stage pixels and gain. Set width to the stage width. Edit the sounds mapping in the score JSON. The editor shows the imported cues in gold. The renderer uses the frame clock for placement and stage position for stereo panning.

## Export directly to FFmpeg

```powershell
& $py engines/animation/capture.py out/flight/game --godot $godot --size 540x960 --scale 2 --frames 1800 --fps 60 --audio out/flight/mix.wav --out out/flight/replay.mp4
```

Use the actual viewport size. The wrapper launches the project's main scene with a fixed simulation clock. The capture script streams RGB frames over a temporary loopback socket into FFmpeg. It avoids intermediate image files. The optional WAV is padded or cut to the movie duration. Game audio is disabled during capture. Use `"assetforge-capture" in OS.get_cmdline_user_args()` to switch an audio-clock replay to frame-based simulation. Use deterministic input and seeds. The tool checks the received byte count, Godot log, encoded frame count, duration and dimensions. Inspect a short pilot for scene content and alignment. A file with the expected number of frames can still contain the wrong scene.
