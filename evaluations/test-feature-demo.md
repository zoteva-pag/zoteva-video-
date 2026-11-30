# Evaluation 2 — 60-second feature demonstration (vertical 9:16, captions on)

**Inputs:** `results/t2/script.txt` (16 sentences) + scratch voice (Kokoro `af_heart`, 56.3 s).
**Output:** 1080×1920, 59.13 s, burned-in captions with active-word highlight.

| Stage | Result |
|---|---|
| Alignment | forced alignment (independent free-decode agreement 83%, no skipped/ad-lib runs) |
| Storyboard | 8 scenes; pacing check initially warned on 12 s search scene → heuristic upgraded to count anchor beats |
| Verified facts on screen | 10,554 NKP precedents · 10,980 bulletin judgments · 740 acts/regulations · 34,058 sections, with source note "hellowokil.com, नोभेम्बर २०२६"; three trust principles verbatim from the site |
| QC | PASS — voice sync +3 ms, −14.0 LUFS, −1.0 dBTP, no black/frozen/silence issues |

## Issues found and fixed
1. **Captions covered UI cards** in portrait → new caption-safe zone: every scene's content area shrinks when captions are on.
2. Draft paper overflowed the left edge in portrait → width corrected.
3. Search scene showed an empty results box for ~4 s while the voice listed example queries → card now grows when
   results arrive; search box glows on "land encroachment"; example chips light up exactly when spoken.
