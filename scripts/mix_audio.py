#!/usr/bin/env python3
"""Mix the final soundtrack with FFmpeg: voice (dominant, timing untouched) + music bed
ducked under the voice (sidechain compression) + timed sound effects, then two-pass
EBU R128 loudness normalisation.

Voice chain: delay -> high-pass 70 Hz -> [optional FFT denoise] -> gentle compression -> de-click limiter.
The voice is never time-stretched, pitch-shifted or cut.

Usage:
  mix_audio.py --timeline timeline.json --voice voice.wav [--music music.wav] --sfx-dir assets/sfx \
               --out mix.wav [--target -14] [--music-db -17] [--denoise]
Targets: -14 LUFS (YouTube/social), -16 LUFS (web/presentations), true peak -1 dBTP.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import die, need, read_json, run  # noqa: E402


def build_graph(tl, has_music, sfx_inputs, denoise, music_db):
    D = int(round(tl["voice"]["delay"] * 1000))
    total = tl["duration"]
    parts = []
    vchain = f"[0:a]aresample=48000,aformat=channel_layouts=stereo,adelay={D}|{D},highpass=f=70"
    if denoise:
        vchain += ",afftdn=nf=-25:tn=1"
    vchain += ",acompressor=threshold=-20dB:ratio=2.5:attack=8:release=180:makeup=2dB,apad"
    vchain += f",atrim=0:{total:.3f}[v]"
    parts.append(vchain)
    parts.append("[v]asplit=2[vmix][vsc]")
    mix_in = ["[vmix]"]
    idx = 1
    if has_music:
        parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={music_db}dB,apad,atrim=0:{total:.3f},"
                     f"afade=t=out:st={max(total - 2.5, 0):.3f}:d=2.5[mus]")
        parts.append("[mus][vsc]sidechaincompress=threshold=0.025:ratio=5:attack=120:release=650:makeup=1[duck]")
        mix_in.append("[duck]")
        idx += 1
    else:
        parts.append("[vsc]anullsink")
    for k, fx in enumerate(sfx_inputs):
        ms = int(round(fx["time"] * 1000))
        parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={fx['gain_db']}dB,adelay={ms}|{ms}[s{k}]")
        mix_in.append(f"[s{k}]")
        idx += 1
    parts.append(f"{''.join(mix_in)}amix=inputs={len(mix_in)}:normalize=0:duration=first,"
                 f"atrim=0:{total:.3f},alimiter=limit=0.89:attack=3:release=60[mix]")
    return ";".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--music")
    ap.add_argument("--sfx-dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", type=float, default=-14.0)
    ap.add_argument("--music-db", type=float, default=-17.0, help="music bed gain before ducking")
    ap.add_argument("--denoise", action="store_true")
    a = ap.parse_args()
    need("ffmpeg")
    tl = read_json(a.timeline)
    sfx = []
    for fx in tl.get("sfx", []):
        p = Path(a.sfx_dir or "") / f"{fx['name']}.wav"
        if not p.exists():
            print(f"WARNING: sfx '{fx['name']}' not found at {p}; skipped", file=sys.stderr)
            continue
        sfx.append({**fx, "path": str(p)})
    inputs = ["-i", a.voice]
    if a.music:
        inputs += ["-i", a.music]
    for fx in sfx:
        inputs += ["-i", fx["path"]]
    graph = build_graph(tl, bool(a.music), sfx, a.denoise, a.music_db)
    tmp = Path(a.out).with_suffix(".premaster.wav")
    run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[mix]",
         "-ar", "48000", "-c:a", "pcm_s24le", str(tmp)])
    # two-pass loudnorm
    r = run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af",
             f"loudnorm=I={a.target}:TP=-1.0:LRA=11:print_format=json", "-f", "null", "-"], check=False)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        die("loudnorm measurement failed")
    meas = json.loads(m.group(0))
    af = (f"loudnorm=I={a.target}:TP=-1.0:LRA=11:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
          f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", str(tmp), "-af", af + ",aresample=48000",
         "-c:a", "pcm_s24le", a.out])
    tmp.unlink(missing_ok=True)
    print(f"mix -> {a.out}  (voice delay {tl['voice']['delay']}s, music={'yes' if a.music else 'no'}, {len(sfx)} sfx, "
          f"target {a.target} LUFS; pre-norm {meas['input_i']} LUFS)")


if __name__ == "__main__":
    main()
