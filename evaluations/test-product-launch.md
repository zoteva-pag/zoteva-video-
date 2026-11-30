# Evaluation 3 — Cinematic product launch (with Blender 3D)

**Inputs:** `results/t3/script.txt` (cinematic, 10 short sentences) + scratch voice (Kokoro `bm_george`, 0.9× pace, 31.1 s).
**Output:** 1920×1080, 35.3 s, cinematic procedural music bed (D minor, swells on the name reveal and sign-off).

| Stage | Result |
|---|---|
| Alignment | forced alignment, 100% coverage |
| 3D | `law_library` (180 frames) and `scales_of_justice` (100 frames, damped settle at frame 72) rendered headlessly with EEVEE, delivered as PNG sequences into `BlenderClip` scenes |
| Story | library (3D) → statement → product proof (search) → iris name reveal → promise cards → scales (3D) → sign-off |
| QC | **PASS** on every check — voice sync +2 ms, −14.0 LUFS, −1.0 dBTP, no frozen frames |

## Issues found and fixed
1. Ubuntu's Blender build lacks OpenImageDenoise → `lib.py` detects it and compensates (more samples), never crashes.
2. Cycles CPU = 68 s/frame in the 2-core sandbox; EEVEE with software OpenGL worked headless (~10 s/frame at 8 samples).
   Sandbox clips were rendered at 67% resolution (1286×723) and scaled in Remotion — **on a GPU machine render at 100%**.
3. Scales framing cropped the base → camera/lens adjusted; EEVEE metals looked black → world light raised for EEVEE.
4. Library first pass was over-lit and washed out → lights retuned to warm pools + cool far fill.
5. Overlay said "lives in volumes" while the voice said "has lived in volumes" → on-screen line corrected to match narration.
6. Preview MP4 failed on odd frame height (723 px) → encoder now pads to even dimensions.

## Limits of this test
- Scratch TTS voices, not human recordings. English narration (Kokoro has no Nepali voice); Nepali alignment is
  covered in `test-audio-synchronization.md`.
- Visual/motion quality judged from contact sheets and extracted frames, not by watching at speed; audio judged by
  measurements (loudness, peaks, sync), not by listening. Have a human review the sample videos.
