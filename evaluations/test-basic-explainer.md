# Evaluation 1 — 30-second SaaS product introduction

**Inputs:** `results/t1/script.txt` (English, 7 lines) + scratch voice (Kokoro `am_michael`, 33.6 s, 24 kHz —
stand-in for a real recording) + Hello Wokil product profile.
**Outputs:** 16:9 1920×1080 and 1:1 1080×1080, 36.65 s, H.264 CRF 16 + AAC 320k, −14 LUFS.

| Stage | Result |
|---|---|
| Inspection | 33.55 s, SNR ≈ 51 dB, warning: 24 kHz source (resampled to 48 kHz) |
| Alignment | pocketsphinx forced alignment, 100% coverage, 10 sentences |
| Storyboard | 7 scenes, 7 different transitions, 15 timed SFX (`results/t1/storyboard.md`) |
| Scenes | ArchiveShelf (site hero line) → KineticHeadline → CaseInput → NitiProgress → DraftReview → Statement → EndCard |
| QC 16:9 | PASS_WITH_WARNINGS — every technical check passed; voice sync +3 ms; warning = 4.5 s end-card hold (fixed later with end-card drift) |
| QC 1:1 | same as 16:9 |

## Issues found by inspection and fixed (engine-level, benefit every future video)
1. Headline column too narrow → ugly wraps ("the / precedents,"). Wider heading column, smaller UI card.
2. UI text too small for video → UI type scale +15–25%.
3. Approval pill duplicated the button text → pill retires on approval.
4. **Camera pan exposed the frame edge** (navy strip) → camera translation now clamped to the zoom overscan.
5. **QC found full-range `yuvj420p` output** → renderer forced to BT.709 limited range.
6. **QC clipping false alarm** (mono downmix inflated peaks ×1.41) → clipping now measured per channel.
7. **Empty stage during transitions** (content started after wipes/slides finished; seen in mid-transition frames)
   → scene timebase now starts 60% into the transition; anchors shift equally, so voice sync is unchanged.
8. Square format reused landscape side-by-side layouts → square now stacks like vertical; headlines use balanced wrapping.
