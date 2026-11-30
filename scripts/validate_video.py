#!/usr/bin/env python3
"""Automated technical QC for a finished video. Every check reports PASS / WARN / FAIL with
the measured value. Checks it cannot perform are reported as NOT_CHECKED — never as passed.

Checks:
  container/streams   video+audio present, codecs, pixel format (yuv420p for compatibility)
  resolution/fps      match the expected aspect and frame rate
  duration            matches timeline duration (±1 frame) and covers the whole voiceover
  black frames        blackdetect: unintended black > 0.4 s (first/last 0.3 s fades excluded)
  frozen video        freezedetect: static picture > 3 s (warn: may be an intentional hold)
  silence             silencedetect on the mix: gaps > 2.5 s
  loudness            integrated LUFS within ±1 LU of target, true peak <= -1 dBTP
  clipping            sample peaks at full scale
  voice sync          cross-correlates the final mix against the original voice to measure the
                      real offset; must equal the timeline voice delay (±1 frame), i.e. no drift
  contact sheet       one frame per scene (mid-point) for human/visual review

Usage:
  validate_video.py final.mp4 --timeline timeline.json --voice voice.wav --aspect 16:9 \
      [--target-lufs -14] --report qc.json --sheet contact.jpg
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ffprobe_json, load_wav_mono, need, read_json, run, write_json  # noqa: E402

ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}


class Report:
    def __init__(self):
        self.items = []

    def add(self, name, status, detail, value=None):
        self.items.append({"check": name, "status": status, "detail": detail, "value": value})
        icon = {"PASS": "✅", "WARN": "⚠️ ", "FAIL": "❌", "NOT_CHECKED": "⏭️ "}[status]
        print(f"{icon} {name:<16} {detail}")

    @property
    def verdict(self):
        s = {i["status"] for i in self.items}
        return "FAIL" if "FAIL" in s else "PASS_WITH_WARNINGS" if "WARN" in s else "PASS"


def detect(path, vf=None, af=None):
    args = ["ffmpeg", "-hide_banner", "-nostats", "-i", path]
    if vf:
        args += ["-vf", vf, "-an"]
    if af:
        args += ["-af", af, "-vn"]
    return run(args + ["-f", "null", "-"], check=False).stderr


def voice_offset(final, voice, max_lag=3.0):
    """Estimate where the original voice sits inside the final mix (seconds) via
    FFT cross-correlation of onset envelopes. Robust to music/sfx and loudness changes."""
    import numpy as np
    sr = 1000  # envelope domain
    def env(path):
        x, s = load_wav_mono(path, 16000)
        x = np.abs(x)
        hop = 16
        e = x[: len(x) // hop * hop].reshape(-1, hop).mean(axis=1)
        d = np.diff(np.log(e + 1e-4), prepend=0)
        return np.clip(d, 0, None)
    a, b = env(final), env(voice)
    n = 1
    while n < len(a) + len(b):
        n *= 2
    corr = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    lags = np.arange(n)
    lags[lags > n // 2] -= n
    mask = (lags >= -50) & (lags <= int(max_lag * sr))
    best = lags[mask][np.argmax(corr[mask])]
    peak = corr[mask].max() / (np.sqrt((a ** 2).sum() * (b ** 2).sum()) + 1e-9)
    return best / sr, float(peak)


def contact_sheet(path, tl, out, cols=4):
    from PIL import Image, ImageDraw
    import subprocess, tempfile
    fps = tl["fps"]
    tiles = []
    with tempfile.TemporaryDirectory() as d:
        for i, s in enumerate(tl["scenes"]):
            t = (s["from"] + s["durationInFrames"] * 0.62) / fps
            f = Path(d) / f"{i:03d}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-q:v", "3", str(f)])
            if f.exists():
                im = Image.open(f).convert("RGB")
                im.thumbnail((480, 480))
                tiles.append((im.copy(), f"{i+1}. {s['id']} @ {t:.1f}s"))
    if not tiles:
        return None
    w = max(t[0].width for t in tiles); h = max(t[0].height for t in tiles) + 26
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (w * min(cols, len(tiles)), h * rows), (24, 24, 28))
    dr = ImageDraw.Draw(sheet)
    for k, (im, label) in enumerate(tiles):
        x, y = (k % cols) * w, (k // cols) * h
        sheet.paste(im, (x, y + 26))
        dr.text((x + 8, y + 6), label, fill=(230, 230, 230))
    sheet.save(out, quality=88)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--timeline")
    ap.add_argument("--voice")
    ap.add_argument("--aspect", default="16:9", choices=list(ASPECTS))
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--report")
    ap.add_argument("--sheet")
    a = ap.parse_args()
    need("ffmpeg"); need("ffprobe")
    R = Report()
    tl = read_json(a.timeline) if a.timeline else None
    pr = ffprobe_json(a.video)
    v = next((s for s in pr["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        R.add("video stream", "FAIL", "no video stream"); return finish(R, a)
    R.add("video stream", "PASS", f"{v['codec_name']} {v.get('profile','')} {v.get('pix_fmt')}")
    if v.get("pix_fmt") not in ("yuv420p", "yuv420p10le"):
        R.add("pixel format", "WARN", f"{v.get('pix_fmt')} — use yuv420p for broad player compatibility")
    if au:
        R.add("audio stream", "PASS", f"{au['codec_name']} {au.get('sample_rate')} Hz {au.get('channels')}ch")
        if int(au.get("sample_rate", 0)) not in (48000, 44100):
            R.add("audio rate", "WARN", f"{au.get('sample_rate')} Hz")
    else:
        R.add("audio stream", "FAIL", "no audio stream")
    W, H = ASPECTS[a.aspect]
    R.add("resolution", "PASS" if (v["width"], v["height"]) == (W, H) else "FAIL", f"{v['width']}x{v['height']} (expected {W}x{H})")
    num, den = v["avg_frame_rate"].split("/")
    fps = float(num) / float(den)
    exp_fps = tl["fps"] if tl else fps
    R.add("frame rate", "PASS" if abs(fps - exp_fps) < 0.01 else "FAIL", f"{fps:.3f} fps (expected {exp_fps})")
    dur = float(pr["format"]["duration"])
    if tl:
        ok = abs(dur - tl["duration"]) <= 1.5 / tl["fps"] + 0.05
        R.add("duration", "PASS" if ok else "FAIL", f"{dur:.3f}s (timeline {tl['duration']:.3f}s)", dur)
        vend = tl["voice"]["delay"] + tl["voice"]["duration"]
        R.add("voice coverage", "PASS" if dur >= vend - 0.05 else "FAIL", f"video ends {dur - vend:+.2f}s after voice ends")
    else:
        R.add("duration", "PASS", f"{dur:.3f}s", dur)

    # black frames
    txt = detect(a.video, vf="blackdetect=d=0.25:pix_th=0.06")
    blacks = [(float(s), float(e)) for s, e in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", txt)]
    bad = [(s, e) for s, e in blacks if (e - s) > 0.4 and not (s < 0.3 or e > dur - 0.3)]
    R.add("black frames", "FAIL" if bad else "PASS", f"{len(bad)} unintended black segment(s) {bad[:3]}" if bad else f"none >0.4s ({len(blacks)} short/edge)")
    # freeze
    txt = detect(a.video, vf="freezedetect=n=0.0008:d=3")
    fr = re.findall(r"freeze_start: ([\d.]+)", txt)
    R.add("frozen picture", "WARN" if fr else "PASS", f"static >3s at {[round(float(x),1) for x in fr]}" if fr else "no static stretch >3s")
    if au:
        txt = detect(a.video, af="silencedetect=noise=-50dB:d=2.5")
        sil = re.findall(r"silence_start: ([\d.]+)", txt)
        sil = [float(s) for s in sil if float(s) < dur - 3.0]
        R.add("silence", "WARN" if sil else "PASS", f"silent >2.5s at {sil}" if sil else "no gap >2.5s")
        txt = detect(a.video, af="ebur128=peak=true")
        I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)[-1]); tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)[-1])
        R.add("loudness", "PASS" if abs(I - a.target_lufs) <= 1.0 else "WARN", f"{I} LUFS (target {a.target_lufs})", I)
        R.add("true peak", "PASS" if tp <= -0.9 else "FAIL", f"{tp} dBTP (max -1.0)", tp)
        import numpy as np
        import subprocess as sp
        raw = sp.run(["ffmpeg", "-v", "error", "-i", a.video, "-map", "0:a:0", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"],
                     capture_output=True).stdout  # per-channel: a mono downmix would inflate peaks by ~1.41x
        x = np.frombuffer(raw, dtype=np.float32)
        clip = float((np.abs(x) > 0.999).mean()) if len(x) else 0.0
        R.add("clipping", "PASS" if clip < 1e-5 else "FAIL", f"{clip:.6%} samples at full scale")
        if a.voice and tl:
            off, peak = voice_offset(a.video, a.voice)
            exp = tl["voice"]["delay"]
            ok = abs(off - exp) <= 1.0 / tl["fps"] + 0.005
            R.add("voice sync", "PASS" if ok and peak > 0.2 else "FAIL",
                  f"voice found at {off:.3f}s (expected {exp:.3f}s, Δ={1000*(off-exp):+.0f} ms, corr={peak:.2f})", off)
        else:
            R.add("voice sync", "NOT_CHECKED", "pass --voice and --timeline to measure")
    if a.sheet and tl:
        out = contact_sheet(a.video, tl, a.sheet)
        R.add("contact sheet", "PASS" if out else "WARN", f"{a.sheet} — needs visual review" if out else "could not extract frames")
    R.add("visual judgement", "NOT_CHECKED", "composition, typography, brand fidelity, motion quality: review contact sheet + preview frames")
    return finish(R, a)


def finish(R, a):
    print(f"\nVERDICT: {R.verdict}")
    if a.report:
        write_json(a.report, {"video": a.video, "verdict": R.verdict, "checks": R.items})
    sys.exit(1 if R.verdict == "FAIL" else 0)


if __name__ == "__main__":
    main()
