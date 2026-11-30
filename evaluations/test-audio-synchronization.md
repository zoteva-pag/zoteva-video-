# Evaluation — audio-to-script synchronisation

**Goal:** prove the recording (not the script) drives timing; measure accuracy; prove mismatches are caught.
**Method:** scratch recordings synthesised sentence-by-sentence with `synth_voice.py --truth`, which records the
exact start/end of every sentence (ground truth). Alignment output scored with `eval_alignment.py`.
Raw log: `results/audio_sync_results.txt`.

| Case | Input | Method chosen | Sentence start MAE | Max | Result |
|---|---|---|---|---|---|
| A | English, read exactly as scripted | pocketsphinx forced alignment (free-decode agreement 87%) | **8 ms** | 17 ms | ✅ "follows the script" |
| B | same audio, no ASR | energy + DP alignment | **7 ms** | 12 ms | ✅ |
| C | English, speaker skipped a sentence, added "Honestly, just", said "locates" for "finds" | free decode (forced alignment refused: 4-word skipped run) | **9 ms** | 26 ms | ✅ skip detected, sentence 4 flagged NOT spoken, ad-lib attached to its sentence |
| D | Nepali (Devanagari) script, Hindi scratch voice, no ASR | energy + DP alignment | **9 ms** | 12 ms | ✅ |
| E | scene plan containing a scene for the skipped sentence | generate_timeline guard | — | — | ✅ refused with an actionable error |

## Failures found and fixed during testing
1. **Forced alignment invented timings for an unspoken sentence** (first run of case C: 1.33 s error, guidance wrongly
   "follows the script"). Fix: forced alignment only when an independent free decode agrees and has no run of ≥3
   skipped/ad-libbed words; mismatch evidence always comes from the independent transcript.
2. **Ad-lib before a sentence** made the cut land after "Honestly, just" (944 ms late). Fix: ad-libs immediately
   preceding a sentence are attached to it.
3. **Misheard first word** ("Niti" decoded as noise) shifted a start by 324 ms; the unspoken neighbour sentence was
   stealing time. Fix: unspoken sentences collapse to zero length; starts snap to the speech onset after the
   previous spoken sentence.
4. **Clean read reported as "partial"** because pocketsphinx free decode is noisy (82% agreement). Fix: forced path
   uses a 70% agreement bar since the forced timings are validated separately.
5. **Pause snapping bug** in energy mode (a word end landing past the pause). Fix: word times clamped to sentence bounds.
6. **`auto` backend crashed** when faster-whisper was installed but could not download its model. Fix: `auto` now
   falls through the chain (ElevenLabs → OpenAI → faster-whisper → pocketsphinx → energy) and records what it tried.

## Not verifiable in this sandbox (implemented, documented)
- ElevenLabs Scribe and OpenAI transcription (no API keys provided) — request/response handling implemented per
  their public APIs; first real run should be checked with a short clip.
- faster-whisper large-v3 (Hugging Face blocked here) — interface implemented; falls back cleanly.
- Real Nepali human speech: test D used a Hindi TTS voice reading Nepali text. Energy alignment is language-agnostic,
  but word-level timing inside Nepali sentences will be approximate until an ASR key is used.

## Final-video sync check
`validate_video.py` cross-correlates each final mix against the raw voice:
t1 16:9 / 1:1 and t2 9:16 measured the voice at **+3 ms** from the timeline offset (tolerance ±33 ms).
