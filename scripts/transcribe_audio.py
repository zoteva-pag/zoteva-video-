#!/usr/bin/env python3
"""Transcribe a voice recording into word-level timestamps.

Backends (pick with --backend, default "auto"):
  elevenlabs     ElevenLabs Scribe API (best for Nepali; word timestamps). Needs ELEVENLABS_API_KEY.
  openai         OpenAI transcription API (whisper-1, word timestamps). Needs OPENAI_API_KEY.
  faster-whisper Local Whisper via CTranslate2 (pip install faster-whisper). Models download from
                 Hugging Face on first use. Use large-v3 for Nepali, small/medium for English.
  pocketsphinx   Local, offline, English only. With --script it runs true *forced alignment*
                 (very accurate timing for English when the script matches the read).
  none           Skip ASR. align_script.py then uses language-agnostic energy alignment.

"auto" order: elevenlabs (ELEVENLABS_API_KEY set) -> pocketsphinx (English only) -> none (energy alignment).
              OpenAI and faster-whisper run only when requested with --backend.

Output (JSON): {backend, model, language, duration, text, words:[{w,start,end,conf}]}

Usage:
  transcribe_audio.py voice.wav --lang ne --script script.txt --out project/words.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import mimetypes
import os
import sys
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import die, ffprobe_json, load_wav_mono, write_json  # noqa: E402


# ---------------------------------------------------------------- helpers
def _multipart(fields: dict, file_field: str, file_path: Path):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for k, v in fields.items():
        vals = v if isinstance(v, list) else [v]
        for val in vals:
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{val}\r\n".encode()
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{file_path.name}\"\r\n"
             f"Content-Type: {mime}\r\n\r\n").encode()
    body += file_path.read_bytes() + b"\r\n" + f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def _post(url: str, headers: dict, body: bytes, ctype: str) -> dict:
    req = urllib.request.Request(url, data=body, method="POST", headers={**headers, "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
        die(f"{url} -> HTTP {e.code}: {e.read().decode()[:800]}")


# ---------------------------------------------------------------- backends
KEYTERMS: list[str] = []


def be_elevenlabs(audio: Path, lang: str | None, script: str | None, model: str | None):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        die("ELEVENLABS_API_KEY is not set.")
    model = model or os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v2")
    fields = {"model_id": model, "timestamps_granularity": "word", "tag_audio_events": "false"}
    if lang:
        fields["language_code"] = lang  # ISO-639-1 or -3 accepted (e.g. "ne")
    if KEYTERMS:  # biases recognition toward brand/legal terms (ElevenLabs adds a surcharge)
        fields["keyterms"] = KEYTERMS[:1000]
    body, ct = _multipart(fields, "file", audio)
    data = _post("https://api.elevenlabs.io/v1/speech-to-text", {"xi-api-key": key}, body, ct)
    words = [{"w": w["text"], "start": w["start"], "end": w["end"], "conf": round(float(w.get("logprob", 0) or 0), 3)}
             for w in data.get("words", []) if w.get("type", "word") == "word"]
    return words, model, data.get("language_code", lang), data.get("text", "")


def be_openai(audio: Path, lang: str | None, script: str | None, model: str | None):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        die("OPENAI_API_KEY is not set.")
    model = model or "whisper-1"  # word timestamps are supported on whisper-1
    fields = {"model": model, "response_format": "verbose_json", "timestamp_granularities[]": ["word", "segment"]}
    if lang:
        fields["language"] = lang
    if script:
        fields["prompt"] = script[:800]  # vocabulary hint (names, legal terms)
    body, ct = _multipart(fields, "file", audio)
    data = _post("https://api.openai.com/v1/audio/transcriptions", {"Authorization": f"Bearer {key}"}, body, ct)
    words = [{"w": w["word"], "start": w["start"], "end": w["end"], "conf": None} for w in data.get("words", [])]
    return words, model, data.get("language", lang), data.get("text", "")


def be_faster_whisper(audio: Path, lang: str | None, script: str | None, model: str | None):
    from faster_whisper import WhisperModel  # type: ignore

    model = model or ("large-v3" if lang not in (None, "en") else "small.en" if lang == "en" else "large-v3")
    device = os.environ.get("WHISPER_DEVICE", "auto")
    compute = os.environ.get("WHISPER_COMPUTE", "default")
    m = WhisperModel(model, device=device, compute_type=compute)
    segs, info = m.transcribe(str(audio), language=lang, word_timestamps=True, vad_filter=True,
                              initial_prompt=(script[:600] if script else None), beam_size=5)
    words, text = [], []
    for s in segs:
        text.append(s.text)
        for w in s.words or []:
            words.append({"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3), "conf": round(w.probability, 3)})
    return words, model, info.language, "".join(text).strip()


_G2P_DI = [("tion", "SH AH N"), ("sh", "SH"), ("ch", "CH"), ("th", "TH"), ("ng", "NG"), ("ph", "F"), ("ee", "IY"),
           ("oo", "UW"), ("ai", "AY"), ("ay", "EY"), ("ou", "AW"), ("ck", "K"), ("kh", "K"), ("gh", "G"), ("bh", "B"),
           ("dh", "D"), ("qu", "K W")]
_G2P_1 = {"a": "AA", "b": "B", "c": "K", "d": "D", "e": "EH", "f": "F", "g": "G", "h": "HH", "i": "IH", "j": "JH",
          "k": "K", "l": "L", "m": "M", "n": "N", "o": "OW", "p": "P", "q": "K", "r": "R", "s": "S", "t": "T",
          "u": "UH", "v": "V", "w": "W", "x": "K S", "y": "Y", "z": "Z", "'": ""}


def naive_g2p(word: str) -> str:
    """Rough CMU-phone spelling for out-of-dictionary words (brand names, Nepali terms in English VO)."""
    out, i = [], 0
    while i < len(word):
        for di, ph in _G2P_DI:
            if word.startswith(di, i):
                out.append(ph); i += len(di); break
        else:
            ch = word[i]
            if ch == "y" and i == len(word) - 1:
                out.append("IY")
            elif ch.isdigit():
                pass
            else:
                out.append(_G2P_1.get(ch, ""))
            i += 1
    return " ".join(p for p in " ".join(out).split() if p) or "AH"


def be_pocketsphinx(audio: Path, lang: str | None, script: str | None, model: str | None):
    if lang not in (None, "en"):
        die("pocketsphinx backend supports English only. Use elevenlabs/openai/faster-whisper or --backend none.")
    import re
    from pocketsphinx import Decoder  # type: ignore

    samples, sr = load_wav_mono(audio, 16000)
    import numpy as np
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()
    frame = 0.01

    def free_decode():
        d = Decoder(samprate=16000, loglevel="FATAL")
        d.start_utt(); d.process_raw(pcm, full_utt=True); d.end_utt()
        return [{"w": re.sub(r"\(\d+\)$", "", sg.word), "start": round(sg.start_frame * frame, 3),
                 "end": round((sg.end_frame + 1) * frame, 3), "conf": None}
                for sg in d.seg() if not sg.word.startswith(("<", "["))]

    mode, words = "decode", free_decode()
    asr_free = None
    if script and words:
        # Only force-align when the recording really follows the script; forced alignment against a
        # script the speaker did not read would silently produce confident but wrong timings.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from align_script import nw_align, norm as _n
        S = [_n(t) for t in script.split() if _n(t)]
        A = [_n(w["w"]) for w in words]
        ops = nw_align(S, A, thr=0.6)
        cov = sum(1 for op in ops if op[0] == "match") / max(len(S), 1)

        def longest(kind):
            best = cur = 0
            for op in ops:
                cur = cur + 1 if op[0] == kind else 0
                best = max(best, cur)
            return best
        gap_del, gap_ins = longest("del"), longest("ins")
        print(f"pocketsphinx: free-decode/script agreement {cov:.0%}, longest skipped run {gap_del}, longest ad-lib run {gap_ins}", file=sys.stderr)
        if cov >= 0.55 and gap_del < 3 and gap_ins < 3:
            dec = Decoder(samprate=16000, loglevel="FATAL")
            toks = [re.sub(r"[^a-z0-9']", "", t.lower()) for t in re.split(r"\s+", script)]
            toks = [t for t in toks if t and not t.isdigit()]
            oov = sorted({t for t in toks if not dec.lookup_word(t)})
            for t in oov:  # naive grapheme->phoneme so brand names still anchor acoustically
                dec.add_word(t, naive_g2p(t), True)
            if oov:
                print(f"pocketsphinx: added {len(oov)} out-of-dictionary word(s) with naive pronunciations: {oov[:12]}", file=sys.stderr)
            dec.set_align_text(" ".join(toks))
            dec.start_utt(); dec.process_raw(pcm, full_utt=True); dec.end_utt()
            if dec.hyp() is not None:
                fw = [{"w": sg.word, "start": round(sg.start_frame * frame, 3), "end": round((sg.end_frame + 1) * frame, 3), "conf": None}
                      for sg in dec.seg() if not sg.word.startswith(("<", "["))]
                if fw:
                    asr_free = words
                    words, mode = fw, "forced-align"
        else:
            print("pocketsphinx: recording diverges from the script -> keeping free-decode words (mismatch path)", file=sys.stderr)
    if not words:  # no script, or alignment failed (script/audio mismatch) -> free decoding
        words = free_decode()
    if asr_free:
        be_pocketsphinx.independent_asr = asr_free  # kept for mismatch reporting
    return words, f"pocketsphinx-en-us:{mode}", "en", " ".join(w["w"] for w in words)


BACKENDS = {"elevenlabs": be_elevenlabs, "openai": be_openai, "faster-whisper": be_faster_whisper,
            "pocketsphinx": be_pocketsphinx}


def auto_chain(lang: str | None) -> list[str]:
    chain = []
    if os.environ.get("ELEVENLABS_API_KEY"):
        chain.append("elevenlabs")
    # Zoteva decision (2026-11-29): ElevenLabs Scribe is the transcription engine. Local Whisper is never
    # auto-selected; use --backend faster-whisper explicitly if ever needed.
    if lang in (None, "en") and importlib.util.find_spec("pocketsphinx"):
        chain.append("pocketsphinx")
    return chain + ["none"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--lang", default=None, help="ISO-639-1 code: ne, en, hi ...")
    ap.add_argument("--script", help="script text file (vocabulary hint / forced alignment)")
    ap.add_argument("--backend", default="auto", choices=["auto", "none", *BACKENDS])
    ap.add_argument("--model", default=None, help="ElevenLabs: scribe_v2 (default) or scribe_v3; or set ELEVENLABS_STT_MODEL")
    ap.add_argument("--keyterms", default="", help="comma-separated terms to bias ElevenLabs toward, e.g. 'Hello Wokil,Niti AI,ने.का.प.'")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    audio = Path(a.audio)
    if not audio.exists():
        die(f"{audio} not found")
    script = Path(a.script).read_text(encoding="utf-8") if a.script else None
    KEYTERMS.extend(t.strip() for t in a.keyterms.split(",") if t.strip())
    chain = auto_chain(a.lang) if a.backend == "auto" else [a.backend]
    dur = float(ffprobe_json(audio)["format"]["duration"])
    tried = []
    for backend in chain:
        if backend == "none":
            write_json(a.out, {"backend": "none", "model": None, "language": a.lang, "duration": dur, "text": "",
                               "words": [], "tried": tried})
            print("No ASR backend available" + (f" (tried: {tried})" if tried else "") +
                  "; align_script.py will use language-agnostic energy alignment.")
            return
        print(f"Transcribing with backend={backend} ...")
        try:
            words, model, lang, text = BACKENDS[backend](audio, a.lang, script, a.model)
            break
        except (Exception, SystemExit) as e:  # auto mode falls through to the next backend
            if a.backend != "auto":
                raise
            msg = str(e).splitlines()[-1][:160] if str(e) else type(e).__name__
            print(f"  backend {backend} unavailable: {msg} -> trying next", file=sys.stderr)
            tried.append({"backend": backend, "error": msg})
    words = [w for w in words if w["end"] >= w["start"] and w["w"].strip()]
    out = {"backend": backend, "model": model, "language": lang, "duration": dur, "text": text, "words": words}
    ind = getattr(BACKENDS[backend], "independent_asr", None)
    if ind:
        out["independent_asr_words"] = ind
    write_json(a.out, out)
    print(f"{len(words)} words, {dur:.2f}s -> {a.out}")


if __name__ == "__main__":
    main()
