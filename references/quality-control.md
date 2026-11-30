# Quality control

Two layers: **automated** (validate_video.py measures) and **visual** (you look at frames). A check
is reported as passed only when it was actually performed.

## Automated (validate_video.py)
| Check | Pass criterion |
|---|---|
| video/audio streams | H.264/H.265 + AAC present |
| pixel format | yuv420p, BT.709 limited range |
| resolution / fps | exactly the aspect preset / timeline fps |
| duration | timeline duration ±1.5 frames; covers the whole voice |
| black frames | none > 0.4 s except first/last 0.3 s |
| frozen picture | warn if static > 3 s (end-card holds are acceptable — say so) |
| silence | no gap > 2.5 s before the last 3 s |
| loudness | integrated within ±1 LU of target |
| true peak | ≤ −1.0 dBTP |
| clipping | < 0.001% samples at full scale (per channel) |
| voice sync | voice found in the mix at the timeline delay ±1 frame (cross-correlation) |
| contact sheet | one frame per scene written for review |
Exit code 1 on any FAIL. Re-run after fixes; never edit a report by hand.

## Pre-render (generate_timeline.py warnings)
Coverage of every sentence, scenes ≥ 1 s, hold length vs internal beats, no 3× same transition, no two
consecutive identical scene types, anchors found.

## Visual review (stills + contact sheet) — check every scene
- Composition: one focal point; balanced negative space; nothing touching frame edges; title-safe respected.
- Typography: consistent fonts/weights; no orphan single words on a line; Devanagari matras/conjuncts intact
  (no clipping at mask edges); minimum sizes met; no overlaps.
- Brand: colours from brand.json only; crimson only on CTAs; logo on a light background, undistorted.
- UI fidelity: matches ui-reference; labels/copy verbatim; no invented features; sample data labelled.
- Captions (if on): never cover UI/headlines (portrait reserve zone), active word readable.
- Motion (preview video): beats land on the spoken phrase; no jitter; transitions not repetitive; camera never
  reveals edges; end card holds ≥ 2.5 s.
- Storytelling: hook in ≤ 2 s; one idea per scene; proof shown when claimed; clear CTA.

## Audio review
Listen-equivalent checks when you cannot listen: loudness/true-peak/clipping numbers, voice-sync result,
SFX count per minute (≤ ~60), music bed level (−17 dB before ducking by default). If the user can listen,
ask specifically about music level under voice and any harsh SFX.

## Reporting template
`Verdict: PASS / PASS_WITH_WARNINGS / FAIL` + table of checks with values + list of visual issues found and
fixed + anything NOT_CHECKED and why.
