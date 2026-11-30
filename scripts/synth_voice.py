#!/usr/bin/env python3
"""Generate a SCRATCH / SAMPLE voiceover with Kokoro-82M (Apache-2.0, offline, CPU).

Only for tests, animatics and timing previews before the real recording arrives.
The production rule is unchanged: the user's own recording is the final voice.

Kokoro voices cover English, Hindi, Japanese, Chinese, Spanish, French, Italian, Portuguese.
There is no Nepali voice; for Nepali scratch audio use a Hindi voice (hf_alpha) only as a
rough timing stand-in, never as a deliverable.

Model files (download once, ~120 MB):
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
Point KOKORO_DIR at their folder (default: ~/.cache/kokoro).

Usage:
  synth_voice.py script.txt --voice am_michael --speed 0.98 --out voice.wav [--pause 0.45]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import die  # noqa: E402
from align_script import split_sentences  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--voice", default="am_michael")
    ap.add_argument("--lang", default="en-us", help="kokoro lang code: en-us, en-gb, hi ...")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--pause", type=float, default=0.45, help="silence between sentences (s)")
    ap.add_argument("--lead", type=float, default=0.35, help="leading/trailing room tone (s)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--truth", help="write ground-truth sentence timings (for alignment evaluation)")
    a = ap.parse_args()
    try:
        import numpy as np
        import soundfile as sf
        from kokoro_onnx import Kokoro
    except ImportError:
        die("pip install kokoro-onnx soundfile numpy")
    kdir = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache" / "kokoro"))
    model = next((p for p in [kdir / "kokoro-v1.0.int8.onnx", kdir / "kokoro-v1.0.onnx"] if p.exists()), None)
    if not model or not (kdir / "voices-v1.0.bin").exists():
        die(f"Kokoro model files not found in {kdir}. See the download URLs in --help.")
    k = Kokoro(str(model), str(kdir / "voices-v1.0.bin"))
    text = Path(a.script).read_text(encoding="utf-8")
    sr = 24000
    rng = np.random.default_rng(7)
    room = lambda s: (rng.standard_normal(int(sr * s)) * 0.0004).astype("float32")  # faint room tone, not digital silence
    chunks = [room(a.lead)]
    truth, pos = [], len(chunks[0])
    for i, sent in enumerate(split_sentences(text)):
        audio, sr = k.create(sent, voice=a.voice, speed=a.speed, lang=a.lang)
        au = audio.astype("float32")
        nz = np.nonzero(np.abs(au) > 0.01 * np.abs(au).max())[0]
        s0, s1 = (nz[0], nz[-1]) if len(nz) else (0, len(au))
        truth.append({"i": i, "text": sent, "start": round((pos + s0) / sr, 3), "end": round((pos + s1) / sr, 3)})
        pos += len(au)
        chunks.append(au)
        pause = a.pause * (1.5 if sent.endswith(("?", "!")) else 1.0)
        chunks.append(room(pause)); pos += len(chunks[-1])
    chunks.append(room(a.lead))
    y = np.concatenate(chunks)
    y = y / max(1e-6, np.abs(y).max()) * 0.7
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sf.write(a.out, y, sr, subtype="PCM_24")
    if a.truth:
        import json
        Path(a.truth).write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{a.out}: {len(y)/sr:.2f}s @ {sr} Hz (scratch voice: {a.voice})")


if __name__ == "__main__":
    main()
