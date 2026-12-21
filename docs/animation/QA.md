# Review and troubleshooting

[Install](INSTALL.md) · [Design](STUDIO.md) · [Motion](MOTION.md) · [Export](EXPORT.md)

## Acceptance pass

1. **Master** — Count eyes, feet, weapons and accessories. Check facing, margins, camera and outline at actual size. A convincing thumbnail can hide an extra limb.
2. **Raw footage** — Inspect numbered contact sheets at the start, extension, landing and final frames. Watch for extra limbs, merged boots, flickering marks, sliding feet, zoom and subjects crossing grid cells.
3. **Matte** — Magnify edges over a checker, white and dark ground. Inspect interior holes, detached pixels and disappearing features. Review any abrupt change in `components` or `discardedPixels`. An edge-touch error is a cue to inspect the source and key. Do not crop away a boot.
4. **Stride** — Find two equivalent contact phases with the same foot and direction of travel. Keep the first and exclude the second. Play at least five cycles. Check the last-to-first transition and individual foot speed. `meanStep` is the average absolute byte change between adjacent RGBA cells. `wrapDifference` is the same measure across the seam. A large outlier warrants review. Zero can mean a duplicate. Neither detects anatomical errors.
5. **Atlas** — Check first and last rects, transparent gutter, pivot, blank tail cells, variants and playback direction. Verify the maximum pose fits each direction. Test in a real scene at intended scale. For reactions review the cut to the next action.
6. **Archive** — Retain approved master, both endpoint plates, submitted workflow, model revisions, server version, selected interval, palette, fps, game pivot and rationale. Link final previews in the handoff. A seed alone cannot recreate the pipeline.

## Diagnose a failure

| Symptom | First useful check |
| --- | --- |
| No GPU or failed package install | Verify the server interpreter, device check and driver. Client packages do not provision CUDA. Keep the audio virtual environment separate. |
| Server unreachable or wrong models | Check `COMFY_URL`, `/system_stats` and `/object_info`. Verify the server owns the model root you populated. Restart your own instance to rescan. |
| Same VAE name, unexpected checksum | Compare actual SHA-256 to `models.json`. The production FLUX.2 VAE came from the Dev repository. Preserve any other installation. |
| Download interrupted | Retry `download` with the same root. Review disk space, upstream responses and the .part length. A corrupt completed partial needs moving aside before retry. |
| Node missing or API validation error | Check the tested ComfyUI revision. Compare the reported node ID and input choices. Retain the default IDs when editing the graph. The client expects `out` to return images. |
| Reference output ignores style | Check the trigger and base family, reference framing, and that both guider branches are conditioned by the reference. Change one variable per comparison. |
| Green clothing disappears | Re-stage on magenta, choose matching key and update the prompt, or use a trusted alpha matte. Lowering the threshold removes more pixels. |
| Animation barely moves | Describe a sequence of verbs, give it a distinct endpoint, reduce rigid pose locks or try a different seed. Keep identity, framing and anatomy locks. |
| OOM during sampling or decoding | Release other GPU tasks. Try one subject, batch 1, 384×320 with a matching source and 17 frames. Reduce temporal length or resolution first. Inspect CPU RAM and staging disk. |
| Poll timeout | Check server queue and log. Use `fetch` on the original job before resubmission. A failure in history needs investigation. |
| Feet jitter or the character shrinks | Remove stray pixels, use a shared scale, inspect the lowest point and switch to fixed alignment if a tail or prop is being registered as ground. |
| Muddied colors | Inspect before quantizing. Train a larger palette across representative actions or preserve RGB. Avoid palette generation per frame. |
| Game shows a blank frame or black border | Read `frameCount`, not grid capacity. Check blend mode, atlas sampling, filtering, alpha and pivot conversion. |

## Regression commands

```sh
python -m unittest discover -s engines/animation/tests -v
python engines/animation/forge.py doctor
python engines/animation/models.py verify .cache/ComfyUI/models
```

Only the first command is independent of both models and server. The suite exercises all recipe graph builds, reference conditioning, model coverage, an actual recorded walk, palette reuse, alpha, grid order, edge handling and preservation of unexpected files. Run a real take after changing inference code.

## What was exercised for this release

On a local RTX 4060 Ti 16 GB, ComfyUI revision `eee59185ff4f43ae2d9ad122b245619d27d9daad` ran with custom nodes disabled. Verified all ten existing files by SHA-256 and probed all ten pinned download URLs with byte-range requests. A new client virtual environment installed Pillow 12.3.0, NumPy 2.5.5, OpenCV headless 4.14.0.94 and requests 2.34.2.

The new knight take uses seed 714. Frames 10 through 25 cover the two alternating boot contacts. Compare frame 25 directly with 10. The mean difference between consecutive frames is 8.28 and the wrap difference is 8.28. For the lion, check the front and rear paw pairs separately and watch the tail tip. The lion uses a separate stride pose and frames 0 through 15 of seed 610. Its mean step is 9.64 and wrap difference is 12.02. The earlier walk lost rear contact for three consecutive frames. The regression check samples the bottom three rows of the rear half and verifies the banner uses the complete stride. These measurements describe the selected clips. A frozen limb can still score well, so inspect every pose.

The wizard uses a solo take to avoid a jump in the orb. The goblin and Ent retain their marching takes. The four victory sheets share one grid. The guard uses separate start and end poses. The recover, idle, dash, hop and cast recipes have offline graph coverage only. A clean server installation, a full weight download and alternate GPUs were not tested.
