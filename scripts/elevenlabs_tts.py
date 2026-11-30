#!/usr/bin/env python3
"""Generate the voiceover from the script with ElevenLabs text-to-speech (Nepali supported),
using the /with-timestamps endpoint so every character's start/end time comes back with the
audio. The script's words are written to words.json with exact timings, so alignment is
perfect without a transcription pass.

Usage:
  elevenlabs_tts.py --list-voices
  elevenlabs_tts.py --script script.txt --out voice.wav [--voice-id ID] [--model eleven_v3]
                    [--lang ne] [--stability 0.5] [--similarity 0.75] [--style 0.0] [--speed 1.0] [--seed 42]

Env: ELEVENLABS_API_KEY (required), ELEVENLABS_VOICE_ID (default voice), ELEVENLABS_TTS_MODEL (default eleven_v4,
     which speaks Nepali with a native accent from any voice; falls back to eleven_v3).
Writes: voice.wav (48 kHz) + words.json (next to --out) in transcribe_audio.py format.
Then:   align_script.py --audio voice.wav --script script.txt --words words.json --out alignment.json
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import die, need, write_json  # noqa: E402

API = "https://api.elevenlabs.io/v1"


class ApiError(Exception):
    pass


def _req(method, url, body=None, soft=False):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        die("ELEVENLABS_API_KEY is not set (PowerShell: setx ELEVENLABS_API_KEY \"your-key\", then open a new window).")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
        msg = f"ElevenLabs HTTP {e.code}: {e.read().decode()[:600]}"
        if soft:
            raise ApiError(msg)
        die(msg)


def list_voices():
    data = _req("GET", f"{API}/voices")
    for v in data.get("voices", []):
        labels = v.get("labels") or {}
        print(f"{v['voice_id']}  {v.get('name',''):<28} {labels.get('gender','')} {labels.get('accent','')} {v.get('category','')}")


def chars_to_words(text: str, al: dict) -> list[dict]:
    """Group per-character timings into whitespace-separated words of the ORIGINAL text."""
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s0, e0 = [], "", None, None
    for ch, a, b in zip(chars, st, en):
        if ch.isspace():
            if cur:
                words.append({"w": cur, "start": round(s0, 3), "end": round(e0, 3), "conf": 1.0})
            cur, s0, e0 = "", None, None
            continue
        if s0 is None:
            s0 = a
        cur += ch
        e0 = b
    if cur:
        words.append({"w": cur, "start": round(s0, 3), "end": round(e0, 3), "conf": 1.0})
    return words


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list-voices", action="store_true")
    ap.add_argument("--script")
    ap.add_argument("--out", default="voice.wav")
    ap.add_argument("--voice-id", default=os.environ.get("ELEVENLABS_VOICE_ID"))
    ap.add_argument("--model", default=os.environ.get("ELEVENLABS_TTS_MODEL", "eleven_v4"))
    ap.add_argument("--lang", default="ne")
    ap.add_argument("--stability", type=float, default=0.5)
    ap.add_argument("--similarity", type=float, default=0.75)
    ap.add_argument("--style", type=float, default=0.0)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    if a.list_voices:
        list_voices(); return
    if not a.script:
        die("--script is required")
    if not a.voice_id:
        die("No voice chosen. Run --list-voices and pass --voice-id, or set ELEVENLABS_VOICE_ID.")
    text = " ".join(Path(a.script).read_text(encoding="utf-8").split())  # one paragraph; sentence punctuation drives pauses
    if len(text) > 4800:
        die(f"Script is {len(text)} characters; keep it under ~4800 (a 60-second video needs far less).")
    body = {"text": text, "model_id": a.model,
            "voice_settings": {"stability": a.stability, "similarity_boost": a.similarity, "style": a.style,
                               "use_speaker_boost": True, "speed": a.speed}}
    if a.model != "eleven_multilingual_v2" and a.lang:
        body["language_code"] = a.lang
    if a.seed is not None:
        body["seed"] = a.seed
    print(f"ElevenLabs TTS: voice={a.voice_id} model={a.model} lang={a.lang} chars={len(text)} ...")
    url = f"{API}/text-to-speech/{a.voice_id}/with-timestamps?output_format=mp3_44100_128"
    try:
        data = _req("POST", url, body, soft=True)
    except ApiError as e:
        if a.model == "eleven_v3":
            die(str(e))
        # eleven_v4 (native-accent Nepali) may not be enabled on every plan/endpoint -> fall back to eleven_v3
        print(f"{a.model} failed ({str(e)[:160]}); retrying with eleven_v3", file=sys.stderr)
        body["model_id"] = a.model = "eleven_v3"
        data = _req("POST", url, body)
    out = Path(a.out)
    mp3 = out.with_suffix(".mp3")
    mp3.write_bytes(base64.b64decode(data["audio_base64"]))
    need("ffmpeg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", str(out)], check=True)
    al = data.get("alignment") or data.get("normalized_alignment")
    if not al:
        die("ElevenLabs returned no timing data; run transcribe_audio.py on the audio instead.")
    words = chars_to_words(text, al)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True).stdout.strip() or 0)
    words_path = out.with_name("words.json")
    write_json(words_path, {"backend": "elevenlabs-tts", "model": a.model, "language": a.lang, "duration": dur,
                            "text": text, "words": words, "voice_id": a.voice_id})
    print(f"voice -> {out} ({dur:.1f}s)   timings -> {words_path} ({len(words)} words)")
    if dur > 60:
        print(f"WARNING: {dur:.1f}s is over the 60-second limit — shorten the script or raise --speed slightly (max ~1.1).")


if __name__ == "__main__":
    main()
