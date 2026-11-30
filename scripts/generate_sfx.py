#!/usr/bin/env python3
"""Procedurally synthesise sound effects and an original music bed (numpy/scipy only).

Everything produced here is generated from scratch by this script, so it carries no
third-party licence. It is a dependable, license-clean default; for flagship campaigns
replace the music bed with a properly licensed track (see references/sound-design.md).

SFX names: whoosh, whoosh_soft, click, typing, pop, chime, confirm, impact, riser, tick, paper, swell
Music moods: saas (warm, light pulse), cinematic (minor, slow swells), calm (pads only)

Usage:
  generate_sfx.py sfx --out assets/sfx                     # writes every SFX as 48 kHz WAV
  generate_sfx.py music --mood saas --duration 34 --bpm 96 --out music.wav [--accents 4.2,9.8]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 48000
RNG = np.random.default_rng(1234)


# ---------------------------------------------------------------- primitives
def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def env_adsr(n, a=0.01, d=0.1, s=0.7, r=0.2):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = max(n - a_n - d_n - r_n, 0)
    e = np.concatenate([np.linspace(0, 1, a_n, False), np.linspace(1, s, d_n, False), np.full(s_n, s), np.linspace(s, 0, r_n)])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def bandpass(x, lo, hi, order=2):
    sos = butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], btype="band", output="sos")
    return sosfilt(sos, x)


def lowpass(x, fc, order=2):
    sos = butter(order, min(fc / (SR / 2), 0.99), btype="low", output="sos")
    return sosfilt(sos, x)


def highpass(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), btype="high", output="sos")
    return sosfilt(sos, x)


def sweep_filter_noise(dur, f_start, f_peak, f_end, q=1.2):
    """Noise through a band-pass whose centre moves; processed in short blocks."""
    n = int(dur * SR)
    noise = RNG.standard_normal(n)
    out = np.zeros(n)
    block = 512
    zi = None
    t = np.linspace(0, 1, n)
    centre = np.where(t < 0.55, f_start * (f_peak / f_start) ** (t / 0.55), f_peak * (f_end / f_peak) ** ((t - 0.55) / 0.45))
    for i in range(0, n, block):
        c = centre[min(i + block // 2, n - 1)]
        bw = c / q
        b, a = butter(2, [max(c - bw / 2, 40) / (SR / 2), min(c + bw / 2, SR / 2 - 100) / (SR / 2)], btype="band")
        if zi is None or len(zi) != max(len(a), len(b)) - 1:
            zi = np.zeros(max(len(a), len(b)) - 1)
        out[i:i + block], zi = lfilter(b, a, noise[i:i + block], zi=zi)
    return out


def reverb(x, seconds=1.2, mix=0.25, damp=3000):
    n = int(seconds * SR)
    ir = RNG.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir = lowpass(ir, damp)
    ir /= np.abs(ir).sum() ** 0.5 * 12
    from scipy.signal import fftconvolve
    wet = fftconvolve(x, ir)
    wet = np.pad(wet, (0, max(0, len(x) + n - len(wet))))[: len(x) + n]
    dry = np.pad(x, (0, n))
    return dry * (1 - mix) + wet * mix


def stereo(x, pan=0.0):
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l, x * r], axis=1)


def stereo_sweep(x, p0=-0.6, p1=0.6):
    p = np.linspace(p0, p1, len(x))
    return np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], axis=1)


def norm(x, peak_db=-3.0):
    pk = np.abs(x).max() or 1
    return x / pk * 10 ** (peak_db / 20)


def write(path, x):
    import soundfile as sf
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if x.ndim == 1:
        x = stereo(x)
    sf.write(str(path), x.astype(np.float32), SR, subtype="PCM_24")


# ---------------------------------------------------------------- sound effects
def sfx_whoosh(dur=0.7, soft=False):
    x = sweep_filter_noise(dur, 250, 2600 if not soft else 1600, 700)
    e = np.sin(np.linspace(0, np.pi, len(x))) ** (2.2 if soft else 1.6)
    x = reverb(x * e, 0.6, 0.2)
    return norm(stereo_sweep(x), -6 if soft else -3)


def sfx_click():
    t = t_axis(0.06)
    body = np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 140)
    tr = highpass(RNG.standard_normal(len(t)), 2500) * np.exp(-t * 600) * 0.6
    return norm(reverb(body * 0.6 + tr, 0.25, 0.12), -4)


def sfx_typing(n_keys=14, rate=11.0):
    out = np.zeros(int(SR * (n_keys / rate + 0.3)))
    for k in range(n_keys):
        t0 = int(SR * (k / rate + RNG.uniform(-0.012, 0.012)))
        t = t_axis(0.035)
        f = RNG.uniform(1500, 2600)
        key = (np.sin(2 * np.pi * f * t) * 0.35 + highpass(RNG.standard_normal(len(t)), 2000)) * np.exp(-t * 260)
        key *= RNG.uniform(0.55, 1.0)
        if t0 >= 0:
            out[t0:t0 + len(key)] += key[: len(out) - t0]
    return norm(reverb(out, 0.3, 0.1), -6)


def sfx_pop():
    t = t_axis(0.12)
    f = 900 * np.exp(-t * 18) + 320
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38)
    return norm(reverb(x, 0.3, 0.15), -4)


def sfx_chime(notes=(1318.5, 1975.5), dur=1.6):
    t = t_axis(dur)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (3.2 + i)) * (1 / (i + 1)) +
            0.2 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 7) for i, f in enumerate(notes))
    x[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    return norm(reverb(x, 1.4, 0.3), -5)


def sfx_confirm():
    a = sfx_chime((987.8,), 0.9)
    b = sfx_chime((1479.98,), 1.2)
    out = np.zeros(len(b) + int(0.11 * SR))
    out[: len(a)] += a
    out[int(0.11 * SR):] += b
    return norm(out, -5)


def sfx_impact(dur=2.2):
    t = t_axis(dur)
    f = 38 + 70 * np.exp(-t * 9)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    noise = lowpass(RNG.standard_normal(len(t)), 900) * np.exp(-t * 14) * 0.5
    x = np.tanh((sub + noise) * 1.6)
    return norm(reverb(x, 2.0, 0.35, 1800), -2)


def sfx_riser(dur=2.0):
    t = t_axis(dur)
    p = (t / dur) ** 2
    noise = sweep_filter_noise(dur, 300, 5000, 6000, q=2.0) * p
    tone = np.sin(2 * np.pi * np.cumsum(220 + 660 * p) / SR) * p * 0.25
    return norm(stereo_sweep(reverb(noise + tone, 0.8, 0.25)[: len(t)], -0.2, 0.2), -4)


def sfx_swell(dur=1.6):
    """Reverse-cymbal style swell that ENDS at the hit point (place with offset -dur)."""
    t = t_axis(dur)
    x = highpass(RNG.standard_normal(len(t)), 3000) * (t / dur) ** 3
    return norm(stereo(reverb(x, 0.4, 0.3)[: len(t)]), -8)


def sfx_tick():
    t = t_axis(0.03)
    return norm(np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 400), -10)


def sfx_paper(dur=0.55):
    t = t_axis(dur)
    crackle = (RNG.random(len(t)) > 0.985) * RNG.standard_normal(len(t)) * 2
    hiss = bandpass(RNG.standard_normal(len(t)), 1500, 7000) * 0.5
    x = (crackle + hiss) * np.sin(np.linspace(0, np.pi, len(t))) ** 1.5
    return norm(stereo_sweep(reverb(x, 0.3, 0.1)[: len(t)], 0.3, -0.3), -8)


SFX = {"whoosh": sfx_whoosh, "whoosh_soft": lambda: sfx_whoosh(0.55, True), "click": sfx_click,
       "typing": sfx_typing, "pop": sfx_pop, "chime": sfx_chime, "confirm": sfx_confirm, "impact": sfx_impact,
       "riser": sfx_riser, "swell": sfx_swell, "tick": sfx_tick, "paper": sfx_paper}


# ---------------------------------------------------------------- music
def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


PROGRESSIONS = {
    # (root midi, chord tones as semitone offsets)
    "saas": [(50, [0, 4, 7, 11, 14]), (47, [0, 3, 7, 10, 14]), (43, [0, 4, 7, 11, 14]), (45, [0, 5, 7, 9, 14])],
    "cinematic": [(38, [0, 3, 7, 12, 15]), (34, [0, 4, 7, 12, 14]), (41, [0, 4, 7, 12, 16]), (36, [0, 4, 7, 12, 14])],
    "calm": [(48, [0, 4, 7, 11, 14]), (45, [0, 3, 7, 10, 14]), (41, [0, 4, 7, 11, 14]), (43, [0, 2, 7, 11, 14])],
}


def saw(f, t, detune=0.0):
    ph = (f * (1 + detune)) * t
    return 2 * (ph - np.floor(ph + 0.5))


def make_music(mood="saas", duration=30.0, bpm=96, accents=()):
    prog = PROGRESSIONS[mood]
    beat = 60.0 / bpm
    bar = beat * 4 * (2 if mood == "cinematic" else 1)
    n = int((duration + 2.5) * SR)
    L = np.zeros(n); R = np.zeros(n)
    t_full = np.arange(n) / SR
    n_bars = int(np.ceil((duration + 2.5) / bar))
    for b in range(n_bars):
        root, tones = prog[b % len(prog)]
        s0 = int(b * bar * SR); s1 = min(int((b + 1) * bar * SR + 0.6 * SR), n)
        tt = t_full[s0:s1] - b * bar
        e = env_adsr(s1 - s0, a=0.6 if mood != "saas" else 0.25, d=0.4, s=0.8, r=0.9)
        pad = np.zeros(s1 - s0)
        for i, off in enumerate(tones[:4]):
            f = midi(root + 12 + off)
            pad += (saw(f, tt, 0.003) + saw(f, tt, -0.004)) * (0.5 if i else 0.7)
        pad = lowpass(pad, 900 if mood == "cinematic" else 1400) * e * 0.08
        L[s0:s1] += pad; R[s0:s1] += np.roll(pad, 240)
        # sub bass
        bass = np.sin(2 * np.pi * midi(root) * tt) * env_adsr(s1 - s0, 0.08, 0.3, 0.6, 0.6) * (0.16 if mood != "calm" else 0.08)
        L[s0:s1] += bass; R[s0:s1] += bass
        if mood == "saas":  # soft plucked arpeggio on 8ths + gentle pulse on beats
            for k in range(8):
                p0 = s0 + int(k * beat / 2 * SR)
                ln = int(0.45 * SR)
                if p0 + ln > n:
                    continue
                tp = np.arange(ln) / SR
                f = midi(root + 24 + tones[(k * 2) % len(tones)])
                pl = (np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(2 * np.pi * 2 * f * tp)) * np.exp(-tp * 9) * 0.05
                pan = 0.35 if k % 2 else -0.35
                L[p0:p0 + ln] += pl * (1 - pan); R[p0:p0 + ln] += pl * (1 + pan)
            for k in range(4):
                p0 = s0 + int(k * beat * SR); ln = int(0.25 * SR)
                if p0 + ln > n:
                    continue
                tp = np.arange(ln) / SR
                kick = np.sin(2 * np.pi * (45 + 60 * np.exp(-tp * 30)) * tp) * np.exp(-tp * 16) * 0.1
                L[p0:p0 + ln] += kick; R[p0:p0 + ln] += kick
        if mood == "cinematic":  # slow string-like swell an octave up
            sw = np.zeros(s1 - s0)
            for off in tones[1:4]:
                sw += saw(midi(root + 24 + off), tt, 0.002)
            sw = lowpass(sw, 2200) * np.sin(np.linspace(0, np.pi, s1 - s0)) ** 2 * 0.03
            L[s0:s1] += sw; R[s0:s1] += np.roll(sw, 480)
    for a in accents:  # swell landing exactly on accent times
        sw = sfx_swell(1.4) * 0.5
        e0 = int(a * SR); s0 = e0 - len(sw)
        if s0 > 0 and e0 < n:
            L[s0:e0] += sw[:, 0]; R[s0:e0] += sw[:, 1]
    x = np.stack([L, R], axis=1)
    x = np.stack([reverb(x[:, 0], 2.2, 0.28, 2500)[:n], reverb(x[:, 1], 2.3, 0.28, 2500)[:n]], axis=1)
    x = x[: int((duration) * SR)]
    fi, fo = int(1.2 * SR), int(min(3.0, duration / 4) * SR)
    x[:fi] *= np.linspace(0, 1, fi)[:, None]
    x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    return norm(np.tanh(x * 1.2), -1.5)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("sfx"); s1.add_argument("--out", required=True); s1.add_argument("--only", nargs="*")
    s2 = sub.add_parser("music")
    s2.add_argument("--mood", choices=list(PROGRESSIONS), default="saas")
    s2.add_argument("--duration", type=float, required=True)
    s2.add_argument("--bpm", type=float, default=96)
    s2.add_argument("--accents", default="", help="comma-separated seconds where swells should land")
    s2.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "sfx":
        for name, fn in SFX.items():
            if a.only and name not in a.only:
                continue
            write(Path(a.out) / f"{name}.wav", fn())
            print(f"  {name}.wav")
    else:
        acc = [float(x) for x in a.accents.split(",") if x.strip()]
        write(a.out, make_music(a.mood, a.duration, a.bpm, acc))
        print(f"music ({a.mood}, {a.duration:.1f}s) -> {a.out}")


if __name__ == "__main__":
    main()
