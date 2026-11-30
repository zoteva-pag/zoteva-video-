#!/usr/bin/env python3
"""Inspect every input file before production.

Audio: format, codec, duration, sample rate, channels, integrated loudness (EBU R128),
true peak, clipping ratio, noise floor estimate, leading/trailing silence and pause map.
Video/image: resolution, fps, codec, duration, alpha.

Usage:
  inspect_media.py voice.wav [ref.mp4 logo.png ...] --out project/inspection.json
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ffprobe_json, load_wav_mono, need, run, write_json, fmt_ts  # noqa: E402


def loudness(path: str) -> dict:
    need("ffmpeg")
    res = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], check=False)
    txt = res.stderr
    out = {}
    for key, pat in {
        "integrated_lufs": r"I:\s+(-?[\d.]+) LUFS",
        "loudness_range_lu": r"LRA:\s+(-?[\d.]+) LU",
        "true_peak_dbfs": r"Peak:\s+(-?[\d.]+) dBFS",
    }.items():
        m = re.findall(pat, txt)
        if m:
            out[key] = float(m[-1])
    return out


def pause_map(samples, sr: int, min_pause: float = 0.18, rel_db: float = -32.0) -> dict:
    """Energy-based speech/pause segmentation. Threshold is relative to the loud speech level,
    so it adapts to recordings with different gain and noise floors."""
    import numpy as np

    hop = int(sr * 0.01)
    win = int(sr * 0.03)
    if len(samples) < win:
        return {"pauses": [], "speech": [], "noise_floor_db": None}
    frames = np.lib.stride_tricks.sliding_window_view(samples, win)[::hop]
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    speech_level = np.percentile(db, 90)
    noise_floor = np.percentile(db, 5)
    thr = max(speech_level + rel_db, noise_floor + 6)
    voiced = db > thr
    # smooth: close tiny gaps (<60ms) and drop blips (<50ms)
    def runs(mask):
        out, start = [], None
        for i, v in enumerate(mask):
            if v and start is None:
                start = i
            elif not v and start is not None:
                out.append([start, i]); start = None
        if start is not None:
            out.append([start, len(mask)])
        return out
    sp = runs(voiced)
    merged = []
    for s, e in sp:
        if merged and (s - merged[-1][1]) * 0.01 < 0.06:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    merged = [[s, e] for s, e in merged if (e - s) * 0.01 >= 0.05]
    t = lambda i: round(i * hop / sr + win / sr / 2, 3)
    speech = [[t(s), t(e)] for s, e in merged]
    pauses = []
    for (a, b), (c, d) in zip(speech, speech[1:]):
        if c - b >= min_pause:
            pauses.append({"start": b, "end": c, "dur": round(c - b, 3)})
    return {
        "speech_level_db": round(float(speech_level), 1),
        "noise_floor_db": round(float(noise_floor), 1),
        "snr_estimate_db": round(float(speech_level - noise_floor), 1),
        "threshold_db": round(float(thr), 1),
        "speech": speech,
        "pauses": pauses,
    }


def inspect_audio(path: str, probe: dict) -> dict:
    import numpy as np

    a = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    info = {
        "kind": "audio",
        "codec": a.get("codec_name"),
        "sample_rate": int(a.get("sample_rate", 0)),
        "channels": a.get("channels"),
        "bit_depth": a.get("bits_per_raw_sample") or a.get("sample_fmt"),
        "duration": float(probe["format"].get("duration", 0)),
    }
    info.update(loudness(path))
    samples, sr = load_wav_mono(path, 16000)
    peak = float(np.abs(samples).max()) if len(samples) else 0
    info["sample_peak"] = round(peak, 4)
    info["clipping_ratio"] = round(float((np.abs(samples) > 0.989).mean()), 6) if len(samples) else 0
    pm = pause_map(samples, sr)
    info["analysis"] = pm
    if pm["speech"]:
        info["leading_silence"] = pm["speech"][0][0]
        info["trailing_silence"] = round(info["duration"] - pm["speech"][-1][1], 3)
        total_speech = sum(e - s for s, e in pm["speech"])
        info["speech_ratio"] = round(total_speech / max(info["duration"], 1e-6), 3)
    warnings = []
    if info["sample_rate"] and info["sample_rate"] < 44100:
        warnings.append(f"Sample rate {info['sample_rate']} Hz is below 44.1 kHz; output will be resampled to 48 kHz (no quality gain).")
    if info["clipping_ratio"] > 0.0005:
        warnings.append("Recording has clipped samples; cannot be repaired cleanly — ask for a re-take if audible.")
    if pm.get("snr_estimate_db") is not None and pm["snr_estimate_db"] < 30:
        warnings.append(f"Low SNR (~{pm['snr_estimate_db']} dB): consider gentle noise reduction (mix_audio.py --denoise).")
    if info.get("integrated_lufs") is not None and info["integrated_lufs"] < -30:
        warnings.append("Voice is very quiet; it will be gain-normalised in the mix.")
    long_p = [p for p in pm["pauses"] if p["dur"] > 2.0]
    if long_p:
        warnings.append(f"{len(long_p)} pause(s) longer than 2s: " + ", ".join(fmt_ts(p['start']) for p in long_p) + " — plan visuals to carry them.")
    info["warnings"] = warnings
    return info


def inspect_visual(path: str, probe: dict) -> dict:
    v = next((s for s in probe["streams"] if s["codec_type"] == "video"), None)
    if not v:
        return {"kind": "unknown"}
    fr = v.get("avg_frame_rate", "0/1")
    num, den = (fr.split("/") + ["1"])[:2]
    fps = float(num) / float(den) if float(den) else 0
    is_image = probe["format"].get("format_name", "").endswith("_pipe") or v.get("codec_name") in {"png", "mjpeg", "webp"} and float(probe["format"].get("duration", 0) or 0) < 0.1
    return {
        "kind": "image" if is_image else "video",
        "codec": v.get("codec_name"),
        "width": v.get("width"),
        "height": v.get("height"),
        "pix_fmt": v.get("pix_fmt"),
        "has_alpha": "a" in (v.get("pix_fmt") or "").replace("yuv", "").replace("nv", "") or (v.get("pix_fmt") or "").startswith(("rgba", "yuva", "argb", "bgra")),
        "fps": round(fps, 3) if not is_image else None,
        "duration": float(probe["format"].get("duration", 0) or 0) if not is_image else None,
        "has_audio": any(s["codec_type"] == "audio" for s in probe["streams"]),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", help="write JSON report here")
    args = ap.parse_args()
    report = {}
    for f in args.files:
        p = Path(f)
        if not p.exists():
            report[f] = {"error": "file not found"}
            continue
        if p.suffix.lower() in {".txt", ".md", ".json"}:
            txt = p.read_text(encoding="utf-8", errors="replace")
            report[f] = {"kind": "text", "chars": len(txt), "words": len(txt.split())}
            continue
        probe = ffprobe_json(p)
        kinds = {s["codec_type"] for s in probe["streams"]}
        if kinds == {"audio"}:
            report[f] = inspect_audio(str(p), probe)
        else:
            report[f] = inspect_visual(str(p), probe)
    if args.out:
        write_json(args.out, report)
    for f, r in report.items():
        print(f"== {f}")
        for k, v in r.items():
            if k == "analysis":
                print(f"  analysis: {len(v['speech'])} speech runs, {len(v['pauses'])} pauses, SNR~{v.get('snr_estimate_db')} dB")
            elif k == "warnings":
                for w in v:
                    print(f"  WARNING: {w}")
            else:
                print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
