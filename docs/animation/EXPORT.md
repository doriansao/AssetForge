# Export game-ready sprite sheets

[Setup](INSTALL.md) · [Design](STUDIO.md) · [Direct](MOTION.md) · [QA](QA.md)

All commands in this guide run on the CPU. Use `python engines/animation/sheets.py <command> --help` to inspect options.

## From a frame folder to a sheet

```sh
python engines/animation/sheets.py contact docs/images/animation/input --out out/example/contact.png
python engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --cell 96x88 --columns 8 --padding 4 --fps 16 --loop --colors 24 --out out/example/walk
```

Input is contiguous, zero-based numbered PNGs of identical dimensions. Put images in a fresh folder and name them `000.png`, `001.png` and so on. No labels on the artwork, gutters or mixed takes. Non-numeric names are ignored. Use `contact` to inspect timing before trimming. `--start` is inclusive and `--stop` is exclusive. Only the selected frames are exported.

## What each option changes

| Setting | How to choose |
| --- | --- |
| `--key green` | Default. Reject a pixel when G − max(R,B) ≥ threshold. Clamp residual excess green to five levels. |
| `--key magenta` | Reject when min(R,B) − G ≥ threshold. Use for green subjects. Avoid pink or purple details near the key. |
| `--key sample` | Sample the median RGB of each tile's border. Remove pixels within the threshold in every channel, including enclosed holes. On strongly magenta or green plates, estimate coverage and subtract excess plate color along the edges. Leave clear margins for sampling. |
| `--key alpha` | Preserve existing alpha during extraction. Use for painted cutouts, transparent sequences and external renderers. |
| `--threshold 25` | With `sample`, increase the threshold to remove more background. With `green` or `magenta`, decrease it to remove more. Check hair, claws, enclosed holes and bright colors. |
| `--parts auto` | Keep components larger than 0.1% of the foreground mask. This may discard a detached spark or tiny boot. |
| `--parts largest` | Retain only the largest connected region. Inspect the result before using it on weapons or separate appendages. |
| `--parts all` | Keep all nonempty regions. Use for disjoint sprites or effects after cleaning the source. |
| `--grid 2x2` | Split every source image before keying. Each tile must divide the source evenly. Reading order is left to right, then top to bottom. Default is one character. |
| `--align feet` | Use the lowest visible pixel of each frame for vertical registration. Keeps a grounded walk steady. Horizontal motion stays relative to the clip's shared bounds. A low tail or weapon can fool this method. |
| `--align fixed` | One shared rectangle across the clip. Use for jumping, lifting, falls, flying and secondary motion. Vertical travel is preserved relative to the lowest point in that clip. |
| `--align center` | Center the shared motion rectangle in the cell and export the cell center as pivot. Use for rotating aircraft and projectiles. This preserves motion within the clip. |
| `--align canvas` | Keep native coordinates and soft alpha after extraction, with a cell-center pivot. Set `--cell` to the exact source tile size. Scale must be 1 and source margins must satisfy `--padding`. Use `--key alpha --parts all` to retain faint particles. |
| `--cell 96x88` | Width × height of one output frame. This is independent of inference resolution. |
| `--padding 4` | Minimum transparent gutter inside each cell. Increase for filtering and mipmaps. |
| `--scale 0.16` | Uniform ratio from source pixels to output pixels. Auto-fit is computed once per take and subject. A scale that would clip fails. |
| `--columns 8` | Maximum cells per row. Extra cells in the last row stay empty. |
| `--colors 24` | Learn one palette from visible pixels across every frame and grid subject. Produces `palette.json`. Default preserves RGB. |
| `--palette path.json` | Reuse an approved palette, expressed as an array of RGB byte triples. Cannot be combined with `--colors`. |
| `--fps 16 --loop` | Sets preview timing and JSON playback intent. Looping does not remove a frame or synthesize a seam. GIF timing is rounded to centiseconds. |

### Scale continuity across actions

The packer avoids resizing each frame independently. Independent **clips** still fit separately. To keep the hero's body size stable, prepare the actor at the same pixel height on all source plates. Check the largest extreme pose across the entire action list. Pack each take once, read its `scale` and use the smallest acceptable scale across equally staged takes. Repack all actions with that value. If canvas sizes differ, first normalize them or compensate for the ratio. Maintain a shared anchor landmark when choosing offsets. Fixed alignment does not recover a world coordinate that is missing from the source.

```sh
python engines/animation/sheets.py pack docs/images/animation/input --key magenta --parts largest --scale 0.16 --loop --palette docs/images/animation/walk/palette.json --out out/example/small
```

Except in --align canvas mode, the packer resamples premultiplied color, then thresholds alpha at 96/255 to produce a crisp binary silhouette. Use --align canvas for translucent effects at native resolution. Keep soft shadows, glow and particles in their own layer. For color variants, edit an approved copy of the palette deliberately or remap selected materials using a paint mask. Passing a different palette performs nearest-color reassignment, not an indexed color swap. Compare all silhouettes before shipping.

## Read the output

- `sheet.png` is an RGBA atlas. Each grid subject has a separate `subject-N` folder.
- `sheet.json` stores image name, cell size, columns, frame count, timing, loop flag, scale and a pixel pivot relative to the top left of a cell. `frames[i].rect` is `[x,y,width,height]` in the sheet. `bounds` is the visible rectangle inside that cell as `[left,top,rightExclusive,bottomExclusive]`. `source` records the original index. `components` and `discardedPixels` describe keying before resize.
- `preview-1x.gif` and `preview-4x.gif` show timing against a dark field. They are review media. The transparent PNG is the runtime asset.
- `palette.json` sits at the output root when colors are reduced or supplied.

For the example, 8 columns × 2 rows gives **16 frames**. Other clips have empty trailing cells. Play exactly the number in `frameCount` to avoid a blank frame. The pivot is `[48,84]`. A game's preexisting atlas may use a different layout. Treat the generated JSON as authoritative.

```text
tick = floor(elapsedSeconds * fps)
index = tick % frameCount if loop else min(tick, frameCount - 1)
source = frames[index].rect
topLeft = worldAnchor - pivot * displayScale
drawRegion(texture, source, topLeft, cell * displayScale)
```

### Stabilize an actor across actions

Use the same transparent master PNG and color count for each of an actor's packed sheets. The CPU pass groups visible pixels by hue, limits changes to lightness and color cast, then chooses the nearest master swatch in Lab space. It writes a new sheet, frame metadata and a reusable RGB palette. Keep deliberate flashes, glows and lighting in the game.

```sh
python engines/animation/stabilize.py out/hero/walk/sheet.json --reference out/hero/master.png --colors 64 --out out/hero/walk-final
python engines/animation/stabilize.py out/hero/idle/sheet.json --reference out/hero/master.png --colors 64 --pin-below 70 --out out/hero/idle-final
```

For a planted idle, `--pin-below` copies rows from the given zero-based cell row through the bottom from frame zero. Choose a row through overlapping leg artwork. Verify every frame at the join and omit pinning for steps or jumps. Without pinning the alpha channel stays unchanged. Review each result on light and dark grounds, including rare colors the reference may lack. Use the [contact editor](QA.md#contact-editor-and-automated-review) on the resulting sheet.

### Engine handoff

- **Godot** — Load the PNG as Texture2D. Use Sprite2D regions or create an AtlasTexture per exported rect. With a non-centered sprite set its offset to the negative pivot. Use nearest filtering for integer pixel scaling.
- **Unity** — Slice in Multiple mode. Rectangles use a bottom-left origin, so use `atlasHeight - y - height` for y and `(pivotX/w, 1 - pivotY/h)` for normalized pivots. Keep pixels per unit consistent and test compression on outlines.
- **Custom renderers** — Sample the rectangle in top-left coordinates or convert to your UV convention. Offset the origin when mirroring. Use transparent padding and avoid sampling the next frame.

Use distance-based playback for locomotion if speed changes. Advance the normalized cycle by distance traveled divided by visible stride length. Pause when grounded and stationary. Trigger one-shot actions from state changes. Avoid applying the same jump twice if it is already in the take. Keep gameplay colliders matched to solid artwork and exclude trails and light. No collision data is inferred by AssetForge.
