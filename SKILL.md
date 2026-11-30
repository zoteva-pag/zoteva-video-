---
name: zoteva-video-studio
description: Produce professional, audio-synchronised product videos (SaaS ads, launch films, explainers, feature demos, social cuts) for Hello Wokil and other Zoteva AI products from product info, a script and a voice recording. Handles research, creative direction, alignment, storyboard, Remotion/Blender production, sound design, rendering and QC.
---

# Zoteva Video Studio

Turns **product information + script + voice recording** into finished, on-brand video.
The user's recording is the timing authority; the script supplies meaning and spelling.
Engine: Remotion (React) for design/UI/type, Blender for the rare shots that need real 3D,
FFmpeg for mixing/encoding/QC. All scripts live in `scripts/` and are real, tested tools.

Skill root below = the folder containing this file (`$SKILL`).

## Zoteva house defaults (unless the user says otherwise)
- **Language: Nepali.** Voice, on-screen text and captions in Nepali (Devanagari). On-screen lines come from the
  user's own script or verified product copy — never machine-translated marketing lines.
- **Length: ≤ 60 seconds** (`format.max_duration`, enforced by generate_timeline; the voice is never cut).
- **Formats:** 9:16 (captions on) and 16:9. **Projects live on D:** (e.g. `D:\HelloWokil-Videos\<slug>`), C: is nearly full.
- **Transcription:** ElevenLabs Scribe. **GPU:** local NVIDIA for Blender (`scripts/doctor.py` checks it).
- Windows: use `python` instead of `python3`; first-time setup is `setup_windows.ps1`.

## Non-negotiable rules

1. **Never invent product facts.** Every feature, figure and quote on screen must be ✅ in
   `products/<product>/product-knowledge.md`. If it is not there, verify it on the live site
   first (and update the file) or leave it out. No fake testimonials, stats or customer logos.
2. **Never alter the voice.** No speed change, pitch shift, trimming inside speech or re-ordering.
   Visuals adapt to the audio, not the other way round. `mix_audio.py` only delays and levels it.
3. **No real customer data.** Recreate UI with the product's own public sample data, or fictional
   data labelled "sample" the way the product's site does. Never show signed-in client data.
4. **Recreate, don't fabricate, UI.** UI scenes must match real screens (see `ui-reference/`).
   A capability without a verified screen gets a typographic or metaphor scene, not a fake UI.
5. **Licensed audio only.** Use `generate_sfx.py` (original, licence-free) or a track the user
   supplies/licenses. Never pull music or SFX from the web on assumption.
6. **Report QC truthfully.** A check is "passed" only if a script measured it or you looked at
   the frames. Visual judgement is listed as NOT_CHECKED until you inspect stills.

## Voice source (pick one)
- **ElevenLabs AI voice (Zoteva default):** the user gives only the script. Generate the voice + exact timings:
  `python scripts/elevenlabs_tts.py --script script.txt --out voice.wav` (voice from `ELEVENLABS_VOICE_ID`
  or `--voice-id`; list with `--list-voices`; model `eleven_v4` (native-accent Nepali; auto-fallback `eleven_v3`), `--lang ne`). It writes `words.json` with
  per-word times from ElevenLabs' character alignment → skip transcribe_audio.py and go straight to align_script.py.
  Keep scripts ≤ ~60 s of speech (≈110–130 Nepali words); if longer, shorten the script — never speed the voice past 1.1.
- **Human recording:** the user supplies voice.wav → transcribe_audio.py (ElevenLabs Scribe) → align_script.py.

## Inputs → project folder

Create `projects/<slug>/` (anywhere writable) containing `voice.wav|mp3|m4a`, `script.txt`,
optional `brief.md` (use `templates/video-brief-template.md`), optional `refs/`, and later
`scene_plan.json`, `timeline.json`, `media/`, `renders/`. Product profile = `products/<product>/`
(`product-knowledge.md`, `brand.json`, `logo.png`, `ui-reference/`). New product → copy
`products/_template/` and fill it from research before any creative work.

## Workflow (follow in order; tick `templates/production-checklist.md`)

**A · Input analysis** — `python3 $SKILL/scripts/inspect_media.py voice.wav refs/* --out inspection.json`
Read warnings (sample rate, clipping, SNR, long pauses). Clipping/low SNR → tell the user before continuing.

**B · Product research** — read `products/<product>/product-knowledge.md`; check its "Last verified"
date. If older than the video's purpose tolerates, or the script mentions anything not listed,
re-verify on the live site (browser) and update the file. Pick the 2–4 features the script
actually names; map each to a verified UI or a metaphor.

**C · Creative direction** — read `references/creative-direction.md`. Write the `creative` block
of the scene plan: concept, audience, tone, visual & motion language, colour, type, music, story arc.
Choose a format preset (ad / launch / explainer / feature demo / social) from that reference.

**D · Audio synchronisation** — read `references/audio-analysis.md`.
```
python3 $SKILL/scripts/transcribe_audio.py voice.wav --lang ne|en --script script.txt --out words.json
python3 $SKILL/scripts/align_script.py --audio voice.wav --script script.txt --words words.json --out alignment.json
```
Transcription engine: **ElevenLabs Scribe** (`ELEVENLABS_API_KEY`; add `--keyterms "Hello Wokil,Niti AI,ने.का.प."`).
Auto order: ElevenLabs → pocketsphinx (English only) → none. Whisper/OpenAI run only if explicitly requested.
With no ASR the aligner uses language-agnostic energy alignment (tested ±10 ms on sentence
boundaries for Nepali and English). Act on the printed **Guidance**: skipped sentences, ad-libs
and substitutions must be resolved before planning (captions follow what was spoken).

**E · Storyboard** — author `scene_plan.json` (schema: `templates/scene-plan.example.json`;
scene types: `references/motion-design.md`). Each scene covers whole sentences, has a
transition, camera, anchors (spoken phrases that drive animation beats), SFX and a
storyboard block. Then:
```
python3 $SKILL/scripts/generate_timeline.py --plan scene_plan.json --alignment alignment.json --out timeline.json
python3 $SKILL/scripts/generate_storyboard.py --plan scene_plan.json --timeline timeline.json --out storyboard.md
```
Fix every WARNING (pacing, repeated transitions/types, missing anchors). Share `storyboard.md`
with the user when the brief is high-stakes or ambiguous.

**F · Asset production**
- Music: `generate_sfx.py music --mood saas|cinematic|calm --duration <timeline s> --accents <s,...> --out music.wav`
  (or the user's licensed track as `music.wav`). SFX library: `assets/sfx/` (regenerate with `generate_sfx.py sfx`).
- 3D only when it earns its place (`references/blender-workflow.md`):
  `python3 $SKILL/scripts/blender_render.py law_library|scales_of_justice --project . --name <clip> --param frames=<n> ...`
- **Real app footage (e.g. Niti AI):** `python scripts/capture_app.py login` once (the USER signs in in the window
  that opens — never type credentials), then `python scripts/capture_app.py record --flow templates/capture-flow.niti-search.json --out media/niti-search.mp4`
  (also `capture-flow.niti-draft.json`). It records crisp 30 fps footage with a visible cursor, blurs names listed in
  `redact_text`, starts filming only after `pre_steps` (so private dashboards are never captured), and writes
  `*.marks.json` with frame-exact times of each `mark` (e.g. when the answer appears). Use it with the `VideoClip` scene:
  `"sync": {"mark": <marks.answer>, "at": "<spoken anchor>"}` lands that moment exactly on the words; long AI waits can
  use `playbackRate` 2–4 (screen footage only — never the voice). Prefer a demo account; review every frame for client data.
- Still screenshots → `Screenshot` scene.

**G · Implementation** — the Remotion engine renders `timeline.json` directly; new visual ideas
become new scene components in `remotion/src/scenes/` registered in `remotion/src/registry.ts`
(product-specific UI in its own file). Keep scenes data-driven: copy comes from the plan.

**H · Preview & refinement** (mandatory before final)
```
python3 $SKILL/scripts/render_video.py . --mode stills --aspect 16:9     # key frame per scene, full-res
```
Open the stills (Read tool) and judge them against `references/quality-control.md` §Visual.
Fix weak scenes, re-run stills. Optionally `--mode preview` (half-res video with the real mix).

**I · Final production**
```
python3 $SKILL/scripts/render_video.py . --mode final --aspect 16:9 9:16 1:1 --validate --thumbnail [--codec h265]
```
`--validate` runs `validate_video.py` (resolution, fps, duration, black/frozen frames, silence,
loudness −14 LUFS, true peak, clipping, **measured voice sync**) and writes a contact sheet.
Inspect the contact sheet; fix any FAIL; report WARNs honestly. Deliver: final MP4s,
thumbnails, `storyboard.md`, QC report, and (if asked) `captions` via `timeline.json`.

## Environment

`references/tool-documentation.md` has the technology comparison and architecture;
`references/installation.md` lists dependencies, keys and env vars. Quick check:
`node >=18`, `ffmpeg/ffprobe`, `python3` + `numpy scipy soundfile pillow rapidfuzz`, Chrome
(or let Remotion download Headless Shell), optional `blender` 4.2+, optional ASR key.
First Remotion use: `cd $SKILL/remotion && npm install`. Set `REMOTION_CHROME` to reuse a local Chrome.

## Reference map (load only what the current phase needs)

| Phase | Read |
|---|---|
| B | `products/<p>/product-knowledge.md` |
| C | `references/creative-direction.md` |
| D | `references/audio-analysis.md` |
| E, G | `references/motion-design.md`, `references/video-production.md` |
| F | `references/sound-design.md`, `references/blender-workflow.md` |
| H, I | `references/quality-control.md` |
| setup | `references/installation.md`, `references/tool-documentation.md` |
