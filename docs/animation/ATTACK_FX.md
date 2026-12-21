# Attack effects in Godot 4

[Motion](MOTION.md) · [Contact editor](QA.md#contact-editor-and-automated-review) · [Godot import](PRODUCTION.md#install-sprites-in-godot)

Use `impact` for fists, boots and other attacks that need a contact flash. Use `blade` for a sword or similar weapon whose moving edge should leave a short ribbon. Both modes support flashes. Your game confirms the hit and applies damage. The ribbon follows the swing even on a miss.

## Try the knight

Run from the repository root with the animation Python environment. Substitute an existing Godot project for `game`. Choose a fresh resource name each time. Omit `--godot godot` if you plan to import later in the editor.

```sh
python engines/animation/godot.py docs/images/animation/attack/knight/sheet.json game KnightSlash --track docs/images/animation/attack/knight/contacts.json --attack-fx blade --godot godot
```

Instantiate `res://assetforge/KnightSlash/sprite.tscn` under a Node2D. The attack autoplays once. The included [contact track](../images/animation/attack/knight/contacts.json) traces frames 9–12 and identifies frame 11 as contact. The sword trail appears automatically. Call the hit API only when a target is struck.

```gdscript
@onready var slash = $KnightSlash

func on_confirmed_sword_hit(world_contact: Vector2) -> void:
    slash.get_node("AttackFX").hit(world_contact, false, Color("8bf5ff"))
```

The importer copies `attack_fx.gd` beside the scene and creates an `AttackFX` child. It also keeps the motion metadata on the sprite. Omitting `--attack-fx` keeps the ordinary import. You can still pass `--hit-radius` for the optional circular Area2D. The effect has no collision geometry of its own.

## Mark your own attack

Start from the final packed sheet. Each event uses zero-based packed frame numbers, an inclusive end and integer pixel coordinates from the top left of a cell. Start a fresh track or pass `--track` to revise an existing one.

```sh
python engines/animation/motion.py out/boxer/atlas/sheet.json --edit --out out/boxer/contacts.json
python engines/animation/motion.py out/boxer/atlas/sheet.json --track out/boxer/contacts.json --out out/boxer/review.json
python engines/animation/godot.py out/boxer/atlas/sheet.json game Punch --track out/boxer/contacts.json --attack-fx impact --godot godot
```

**Punches and kicks.** Scrub to full extension, click the glove or boot at the contact point, select `impact` and add the event. An impact import requires at least one such marker. Keep a single-frame event for a sharp strike. Use a longer interval only if the same position is valid throughout. No arc or character afterimage is generated.

**Blades.** Mark `blade_base` where the blade meets the guard and `blade_tip` at its far end. The editor displays a pink base, blue tip and connecting arrow. Add both on every moving frame, with at least two consecutive pairs per swing. Reuse an interval only while that endpoint stays still. Leave the wind-up, idle and recovery unmarked wherever no trail belongs. Separate swings with an unmarked frame. Add an optional `impact` marker if using `hit_marker()`.

Run QA before import. An `invalid_blade` warning identifies a missing, duplicated, coincident or isolated endpoint. The blade importer rejects these tracks before creating the resource folder. A complete pair can still be misplaced, so check both directions at slow speed.

## Trigger contact once

Call one of these methods from the game's confirmed-hit handler, once per intended contact. Do not call it continuously throughout the active window.

- `hit(world_point, heavy, color)` uses a known world-space collision point. Prefer it when physics and animation update at different times.
- `hit_marker(heavy, color)` finds the first impact marker covering the current sprite frame. It returns false and emits nothing if no marker matches. The sprite's pivot, offset, scale, rotation and facing are applied once.

```gdscript
func on_confirmed_punch() -> void:
    var fx = $Punch.get_node("AttackFX")
    fx.radius = 36.0
    fx.hit_marker(true, Color("ffbe56"))
```

A heavy hit adds compact electric sparks and increases the radius by 50%. Flashes stay at the captured world position while the attacker moves. Keep the actor visible and alive for the flash duration of 0.375 seconds. The default radius is 72 world units. Tune it for your game's scale.

## Tune the swing

Set `trail_color`, `lifetime` in seconds and `blade_fraction` on the child. Defaults are cyan, about 83 ms and 28% of blade length. History is stored in world space. Each segment interpolates the hand position, blade length and shortest angle between the measured poses. The trail draws behind the sprite. Test with camera movement and avoid skipping more than half a rotation between samples.

The automatic sampler follows the imported `default` animation. It clears on unmarked frames, a backwards frame change, loop, pause or facing change. Call `reset_trail()` when teleporting or cancelling an attack without changing frames. For another animation, import its own track and scene.

### Custom Godot drawing

For a fixed-timestep replay, preload the installed script. Keep one instance per weapon and free it on exit. Set its `blade` dictionary to the imported child's `blade` data. Each string frame key holds `[tip_x, tip_y, base_x, base_y]`. Call `sample_blade(frame_index, cell_to_world, seconds)` each tick, including unmarked frames. The transform maps cell pixels directly to world positions. Mirroring one axis starts a fresh trail. Translation and rotation preserve the sweep. Call `reset_trail()` for a teleport or an abrupt two-axis flip, which has the same orientation as a rotation. In `_draw()`, call `draw_trail(self, global_transform.affine_inverse(), seconds)` before drawing the sprite. Pass a fourth opacity argument for a controlled fade. For deterministic hit effects use the static `draw_impact(self, local_point, seconds_since_hit, color, radius, heavy)` after drawing the sprite.

## Check the result

Test a whiff, a hit, a mirrored strike, a mid-swing interruption and a repeated attack. A miss should have no impact flash. A new swing should have no line to the previous one. Confirm the ribbon ends at the tip and that scrolling keeps old samples in the world. The Godot runtime test runs during animation test discovery when `godot` is on PATH or `ASSETFORGE_GODOT` points to its executable.
