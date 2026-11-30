# Video production engine (Remotion + FFmpeg)

## Architecture
```
scene_plan.json ─┐
alignment.json ──┴─> generate_timeline.py ─> timeline.json ─┐
                                                           ├─> remotion/render.mjs (bundle once)
brand.json + logo + media/ ──> render_video.py (stage) ────┘      ├─ renderStill (key frames)
voice + music + SFX ─> mix_audio.py (FFmpeg) ─> mix.wav           └─ renderMedia (silent H.264/H.265)
                                    └──────────────> ffmpeg mux (-c:v copy) ─> final.mp4 ─> validate_video.py
```
- **Composition `Main`** (`remotion/src/Root.tsx`) reads everything from props; `calculateMetadata`
  sets fps, duration, width, height per render — one timeline serves every aspect ratio.
- **Sequencing** (`Main.tsx`): scene *k* starts at `from − transitionFrames`; the incoming scene is
  drawn on top of the outgoing one, so the cut lands exactly at `from`. Scene-local time 0 = narrative
  start (`useSceneFrame()`), so anchors are independent of the transition length.
- **Audio**: Remotion renders muted video; the mix is built by FFmpeg (sidechain ducking, loudnorm)
  and muxed with `-c:v copy`. Studio previews can play the voice (`previewAudio: true`).
- **Fonts** are bundled from npm (Fontsource) and awaited with `delayRender` — renders never depend on a CDN.
- **Assets**: `render_video.py` copies the project's `voice`, `media/` and the product profile into
  `remotion/public/` and passes `assetsBase`, so `dir`/`src` props are project-relative.

## Commands
```
render_video.py PROJECT --mode stills  --aspect 16:9 9:16      # full-res key frames for inspection
render_video.py PROJECT --mode preview --aspect 16:9           # half-scale, veryfast, real mix
render_video.py PROJECT --mode final   --aspect 16:9 9:16 1:1 --validate --thumbnail [--codec h265]
render_video.py PROJECT --mode final --frames 300-450          # re-render one scene range for debugging
```
Interactive: `cd remotion && npx remotion studio src/index.ts` then paste a `.props_*.json` as input props.

## Output specs
| Aspect | Size | Use |
|---|---|---|
| 16:9 | 1920×1080 | YouTube, website, presentations |
| 9:16 | 1080×1920 | Reels, Shorts, TikTok, Stories (captions on) |
| 1:1 | 1080×1080 | LinkedIn/Facebook feed |
| 4:5 | 1080×1350 | Instagram feed |
- FPS: 30 default (UI/type). 24 for cinematic-only pieces (set `format.fps`), 60 only for screen-recording-heavy
  demos with fast scrolling. Blender clips must be rendered at the same fps.
- Video: H.264 High, CRF 16, preset medium, yuv420p, BT.709 limited range (`colorSpace: bt709`), +faststart.
  H.265 (`--codec h265`, CRF 20, `hvc1` tag) for smaller archive/delivery files.
- Audio: AAC 320 kb/s, 48 kHz stereo, −14 LUFS integrated (social/YouTube) or −16 (web/presentation), −1 dBTP.

## Performance notes
- Bundle once per render call; stills and video reuse it.
- Concurrency defaults to half the cores. On a laptop expect ~5–15 fps for these scenes at 1080p.
- `--gl swangle` is set for Chrome so CSS filters/blur render identically headless.
- Writes go to `*.partial.mp4` and are renamed only on success (a stopped render never looks finished).

## FFmpeg post tasks
- Mix/master: `mix_audio.py` (see sound-design.md).
- Re-encode for a platform without re-rendering: `ffmpeg -i final.mp4 -c:v libx265 -crf 20 -tag:v hvc1 -c:a copy out.mp4`.
- Burn captions later: captions are rendered by the engine (`captions.enabled`); for an SRT export use the
  `captions.landscape/portrait` arrays in `timeline.json`.
- Trim the end or swap audio only: `-c:v copy` (no re-render).

## DaVinci Resolve hand-off (optional)
Render `--codec prores` via `render.mjs` (ProRes 4444) per scene range, plus `mix.wav` and stems if needed;
import into Resolve for colourist/editor polish. Resolve's scripting API requires Studio and a running GUI,
so it is not automated here.
