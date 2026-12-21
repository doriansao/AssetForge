# From sprite atlas to a scored Godot replay

Run from the AssetForge root. These tools work from your own images and WAVs without model downloads. The commands assume PowerShell, Godot 4 on PATH, FFmpeg and FFprobe. Use the standard animation client for graphics and the separate Python 3.11 environment for audio.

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
& $py engines/animation/godot.py out/flight/jet/bank/01/atlas/sheet.json out/flight/game jet --hit-radius 14 --godot godot
```

The project must already contain project.godot. Choose an unused resource name. The installer writes atlas.png, frames.tres and sprite.tscn under res://assetforge/jet. It honors frame rectangles, timing, looping and the pixel pivot. It uses nearest filtering. The optional circular Area2D is centered on the pivot in native pixels. Set collision layers and masks in the host game. Omit `--godot` for batch work, then run `godot --headless --path out/flight/game --import` once. Open the resulting scene or instantiate it in GDScript. Ordinary animations autoplay. Bank sets start at the nearest level angle.

```gdscript
var jet = preload("res://assetforge/jet/sprite.tscn").instantiate()
add_child(jet)
var angles = jet.get_meta("angles")
var bank = 0.6  # normalized from -1 to +1
jet.frame = roundi((clampf(bank, -1, 1) + 1) * 0.5 * (angles.size() - 1))
```

## Diagnose and recover audio

```powershell
py -3.11 engines/audio/scripts/doctor.py
py -3.11 engines/audio/scripts/doctor.py --repair
```

The first command probes the runtime, installed pins, actual imports, CUDA and the two medium model caches. Cache presence checks file names and nonzero sizes only. Missing weights are advisory. The second command requires a system Python 3.11. It creates an absent environment or backs up a recognized 3.11 configuration and repairs a broken launcher in place. It uses pip for missing or incompatible package pins, installing the CUDA group first and AudioCraft with --no-deps last. That step may require network access. It does not download model weights. An incompatible environment is left untouched.

## Edit a score

```powershell
$audio = "engines/audio/venv/Scripts/python.exe"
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
& $py engines/animation/capture.py out/flight/game --godot godot --size 540x960 --scale 2 --frames 1800 --fps 60 --audio out/flight/mix.wav --out out/flight/replay.mp4
```

Use the actual viewport size. The wrapper launches the project's main scene with a fixed simulation clock. The capture script streams RGB frames over a temporary loopback socket into FFmpeg. It avoids intermediate image files. The optional WAV is padded or cut to the movie duration. Game audio is disabled during capture. Use `"assetforge-capture" in OS.get_cmdline_user_args()` to switch an audio-clock replay to frame-based simulation. Use deterministic input and seeds. The tool checks the received byte count, Godot log, encoded frame count, duration and dimensions. Inspect a short pilot for scene content and alignment. A file with the expected number of frames can still contain the wrong scene.
