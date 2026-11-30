# Audio analysis & synchronisation

The recording is the clock. Every scene boundary, word reveal, UI beat and SFX is derived
from measured speech timing.

## Pipeline
1. `inspect_media.py` — format, sample rate, channels, integrated loudness, true peak, clipping,
   noise floor/SNR, speech runs and pause map, leading/trailing silence, warnings.
2. `transcribe_audio.py` — word timestamps from an ASR backend.
3. `align_script.py` — maps script words onto the recording; mismatch report; transitions list.
4. `generate_timeline.py` — sentences → scene cuts (frames), anchors, SFX times, captions.

## Backends (transcribe_audio.py)
**Zoteva standard: ElevenLabs Scribe** (decided 2026-11-29). `auto` = ElevenLabs → pocketsphinx (English) → energy alignment;
OpenAI and faster-whisper are kept only as explicit `--backend` options. Use `--keyterms` for brand/legal vocabulary
(costs ~20% more per ElevenLabs docs) and `--model scribe_v3` / `ELEVENLABS_STT_MODEL` to switch model.

| Backend | Nepali | English | Word timing | Needs |
|---|---|---|---|---|
| `elevenlabs` (Scribe) | best available | excellent | yes | `ELEVENLABS_API_KEY` (model via `ELEVENLABS_STT_MODEL`, default `scribe_v2`) |
| `openai` (`whisper-1`) | fair | excellent | yes | `OPENAI_API_KEY` |
| `faster-whisper` | use `large-v3` | `small.en`+ | yes | `pip install faster-whisper`; downloads model from Hugging Face; GPU recommended |
| `pocketsphinx` | — | good; **forced alignment** when the read matches | yes | `pip install pocketsphinx` (bundled model, offline) |
| `none` | energy alignment | energy alignment | sentence/phrase level | nothing |

`--script` is passed as a vocabulary hint (OpenAI/faster-whisper) and enables forced alignment
(pocketsphinx). Forced alignment is only used when an independent free decode agrees with the script
(≥55% and no run of ≥3 skipped or ad-libbed words) — otherwise it would invent timings.

## Alignment methods (align_script.py)
- **asr** — fuzzy Needleman–Wunsch between normalised script tokens and spoken tokens (Devanagari digits
  normalised, punctuation stripped). Matched words take real timings; unmatched words interpolate by
  syllable weight. Word edges that fall inside detected pauses snap to speech. Sentence starts snap to the
  speech onset if the first word was misheard; an ad-lib immediately before a sentence is attached to it.
- **energy** — no ASR needed, any language. Pauses are detected relative to the speech level; sentence
  boundaries are chosen by dynamic programming that balances syllable-weighted expected positions
  against real pause positions and lengths.

### Measured accuracy (see evaluations/test-audio-synchronization.md)
| Case | Method | Sentence start MAE |
|---|---|---|
| English, clean read | forced alignment | 8 ms |
| English, clean read | energy only | 7 ms |
| English, speaker skipped a sentence + ad-lib + substitution | ASR + repair | 9 ms (skip detected) |
| Nepali (Devanagari) | energy only | 9 ms |

Word-level timing inside a sentence is approximate with energy alignment (~0.2 s); use an ASR key when
kinetic typography must hit individual words in Nepali.

## Handling script ↔ recording mismatches
The aligner prints **Guidance**. Act on it:
- *Follows the script* → use script wording on screen.
- *Partial match* → captions must show what was spoken. Never put a claim on screen as if narrated when
  the speaker skipped it. Check `mismatch.skipped_script_phrases`, `ad_libs_not_in_script`, `substitutions`.
- *Sentence not spoken* (`not_spoken_sentences`) → `generate_timeline.py` refuses a scene that only covers
  unspoken sentences: fold its visual into a neighbour or ask for a re-record.
- *Major mismatch* → treat the transcript as the narrative; confirm with the user.
- Numbers: VO may say "more than ten thousand" while the screen shows the verified exact figure (10,554) — fine.

## Timing conventions
- `voice_delay` 0.4–1.0 s before the first word (breath/establishing frame). Cinematic: ~1.0 s.
- Visual lead: cuts happen `visual_lead` (0.2–0.3 s) before the sentence's first word, never before the
  previous sentence has finished.
- `tail` 2.4–3.5 s after the last word for the end card and music resolve.
- Anchors: name spoken phrases in the plan (`"anchors": {"results": "Results come back"}`) and drive
  animations with `"at": "results"`. Kinetic text with `"sync": "voice"` reveals each word as spoken
  (4 frames early, to read as simultaneous).

## Recording guidance to give users
48 kHz/24-bit WAV, mono, peaks around −6 dBFS, quiet room, 1 s of room tone at start and end,
consistent distance to the mic. Sentences read with natural pauses help cut placement.
