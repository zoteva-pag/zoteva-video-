# Blender workflow (specialist 3D)

## When to use Blender (and when not)
Use it only when the idea needs physical light, depth or material that 2D cannot fake convincingly:
- heritage/scale establishing shots (a law library aisle), physical metaphors (scales of justice settling),
  product reveal objects, 3D typography for a Latin-script name, environments with parallax and DOF.
Do **not** use it for UI, typography in Devanagari (Blender has no complex-script shaping — conjuncts break),
charts, or anything Remotion can do in 2.5D. Budget: ≤ 2 Blender shots per minute of video.

## Running
```
python3 $SKILL/scripts/blender_render.py SCENE --project PROJECT --name CLIP \
   --param frames=120 --param width=1920 --param height=1080 [--param engine='"EEVEE"'] \
   [--param samples=64 | --param eevee_samples=32] [--param resolution_percentage=100] \
   [--param transparent=true] [--still 40] [--preview-mp4]
```
Output: `PROJECT/media/CLIP/frame_0001.png…` + `clip.json` + `blender.log` (+ `preview.mp4`).
Use in the plan: `{"type":"BlenderClip","props":{"dir":"media/CLIP","frames":120,"overlay":{...}}}`.
Always render a `--still` first and inspect it, then the sequence.

## Scenes available (`blender/scenes/`)
| Scene | Shot | Key params |
|---|---|---|
| `law_library` | slow dolly down an aisle of bound law volumes with gold bands, warm light pools, DOF | `frames, dolly, aisle_len, seed, palette[]` |
| `scales_of_justice` | gold balance settles from imbalance to level, orbit on a navy cyclorama | `frames, settle_frame, orbit_deg, metal, background, rim` |
Shared helpers in `blender/lib.py`: params, render setup (engine detection 4.x/5.x, GPU auto-select,
AgX colour), Principled materials (4.x/5.x input names), primitives, area lights, camera + track-to,
keyframes with easing, still/animation output.

## Writing a new scene
1. Copy a scene file; read params with `lib.params({...defaults})`.
2. Build geometry procedurally (merge many objects into one mesh with `mesh_obj` for speed).
3. Light with 3–5 area lights (key/rim/fill) + a dim world; use brand colours via `hex_lin`.
4. Animate with `lib.key` (bezier ease) or per-frame keys for physics-like motion.
5. End with `lib.finish(sc, P, P["out"])`.

## Engines & performance
| Engine | Quality | Speed (1080p) | Notes |
|---|---|---|---|
| Cycles + GPU + OIDN | best (path traced) | ~2–10 s/frame | default; GPU auto-detected (OptiX/CUDA/HIP/Metal/oneAPI) |
| EEVEE (GPU) | very good | ~0.2–1 s/frame | `engine="EEVEE"`; metals need a brighter world/reflection |
| Cycles CPU, no OIDN | noisy unless high samples | 60+ s/frame | some distro builds (Ubuntu apt) lack OIDN → `lib` raises samples automatically |
Measured in this skill's CPU-only test sandbox (2 cores, software OpenGL): EEVEE ~10 s/frame at 1280×720
with 8 samples; Cycles ~68 s/frame at 960×540. Use a GPU machine for production; for sandbox tests render at
`resolution_percentage=67` and let Remotion scale up (documented in the evaluation).

## Connecting to the video
PNG sequence (RGB, or RGBA with `transparent=true`) → `BlenderClip` (frame-exact, no codec alpha issues).
Same fps as the timeline. Render a few frames more than the scene length (transition overlap); the clip holds
its last frame if the scene runs longer. Overlay text in Remotion, not in Blender.

## Install
Blender 4.2 LTS / 5.x from blender.org (recommended — includes OIDN) or a distro package. Set `BLENDER` if it
is not on PATH. Headless: `blender -b` works without a display; EEVEE needs OpenGL (GPU or Mesa software).
MCP: community "Blender MCP" servers drive a *running GUI* Blender over a socket — useful for interactive
sculpting sessions, not needed for this headless, scripted pipeline.
