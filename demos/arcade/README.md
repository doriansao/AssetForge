# AssetForge Arcade

Build four independent Godot 4 projects from the repository root. Python 3.12, Godot 4 on PATH and first-run package access are enough. No ComfyUI, model weights or AudioCraft required.

```sh
python tools/quickstart.py --install --arcade
```

For portable Windows x64 tools, run `python tools/video_tools.py` once and append `--portable` to the quickstart command. With `--arcade`, capture is opt-in. Append `--video` or `--full` to also record the knight replay on a graphical desktop.

Open any printed `out/quickstart-*/arcade/<game>/project.godot` in Godot and press F5. Press Space to begin and R to restart.

| Project | Play | Automated check |
| --- | --- | --- |
| Breakwater | Steer with arrows. Shoot down 12 fighters with automatic fire. | Projectile contact, damage cooldown, victory |
| Moonfall | Move left or right and jump with Space. Collect the key and reach the gate. | Jump across three ledges and open the gate |
| Voltage | Approach with arrows, tap Space to jab and retreat when the warning appears. | Out-of-range miss and a knockout using impact frames |
| Reef | Click adjacent tiles to swap. Clear 60 pieces within 16 successful swaps. | Search legal moves and resolve cascades to completion |

These short mechanics examples use selected artwork from the original gameplay productions in [the sample library](../../docs/images/animation/arcade). The builder installs animation sheets through `engines/animation/godot.py` and synthesizes the corresponding score and effects through `engines/audio/scripts/arcade.py`. Each generated project includes its own runtime resources. The original scripted video timelines are separate.

## Iterate on one game

After the media setup, use the client interpreter and a new output directory. For example on Windows with portable Godot, run

```powershell
& .cache/sprites/Scripts/python.exe demos/arcade/build.py --game voltage --out out/playtest-01 --test --preview --godot .cache/video-tools/Godot_v4.7.2-stable_win64_console.exe
```

On Linux use `.cache/sprites/bin/python` and a local Godot executable. Omit `--preview` without a graphical desktop. Omit `--game` to build all four. The preview writes the opening screen inside each project. Headless tests exercise the game logic using scripted input. Inspect actual visuals and sound separately.

Edit the source scripts here to keep changes across rebuilds. To swap in a packed animation, copy its atlas and JSON together using the same base name as the sample and update the JSON image field. Keep the feet pivot and review the display scale. For the jab, re-author `jab.json` for the new contact frame and position. The game only triggers the imported impact effect when a jab reaches the enemy.
