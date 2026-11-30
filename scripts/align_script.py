#!/usr/bin/env python3
"""Align the written script to the actual recording. The AUDIO is the timing authority;
the script supplies meaning, correct spelling and sentence structure.

Two methods, chosen automatically:
  asr     words.json has ASR words -> fuzzy Needleman-Wunsch alignment of script tokens to
          spoken tokens. Every script word gets real timing; unmatched words are interpolated.
          A mismatch report lists skipped script phrases, ad-libs and substitutions.
  energy  no usable ASR (e.g. Nepali without an API key) -> language-agnostic alignment:
          speech/pause segmentation + syllable-weighted dynamic programming that snaps
          sentence boundaries to real pauses. Accurate at sentence/phrase level (what scene
          cuts need); word timing inside a sentence is approximate.

Usage:
  align_script.py --audio voice.wav --script script.txt [--words words.json] --out alignment.json
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_wav_mono, read_json, write_json, fmt_ts  # noqa: E402
from inspect_media import pause_map  # noqa: E402

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
SENT_END = re.compile(r"(?<=[.!?।॥])\s+|\n\s*\n|\n")

try:
    from rapidfuzz.fuzz import ratio as _ratio

    def sim(a: str, b: str) -> float:
        return _ratio(a, b) / 100.0
except Exception:  # pragma: no cover
    from difflib import SequenceMatcher

    def sim(a: str, b: str) -> float:
        return SequenceMatcher(None, a, b).ratio()


def norm(tok: str) -> str:
    tok = unicodedata.normalize("NFC", tok).translate(DEV_DIGITS).lower()
    return "".join(ch for ch in tok if not unicodedata.category(ch).startswith(("P", "S")))


def weight(tok: str) -> float:
    """Approximate spoken length in syllables (Latin vowel groups / Devanagari aksharas)."""
    t = norm(tok)
    if not t:
        return 0.3
    if re.search(r"[ऀ-ॿ]", t):
        base = sum(1 for ch in t if unicodedata.category(ch) == "Lo")
        return max(1.0, base * 0.8)
    if t.isdigit():
        return 1.5 * len(t)  # numbers are spoken long ("ten thousand five hundred...")
    return max(1.0, len(re.findall(r"[aeiouy]+", t)))


def split_sentences(script: str) -> list[str]:
    parts = [p.strip() for p in SENT_END.split(script.strip())]
    return [p for p in parts if p and norm(p)]


# ------------------------------------------------------------------ ASR alignment
def nw_align(S: list[str], A: list[str], thr: float = 0.72):
    n, m = len(S), len(A)
    GAP = -1.0
    score = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        score[i][0], back[i][0] = i * GAP, 1
    for j in range(1, m + 1):
        score[0][j], back[0][j] = j * GAP, 2
    sims = {}
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = sim(S[i - 1], A[j - 1]) if S[i - 1] and A[j - 1] else 0.0
            sims[(i, j)] = s
            diag = score[i - 1][j - 1] + (2.0 * s if s >= thr else -1.2)
            up, left = score[i - 1][j] + GAP, score[i][j - 1] + GAP
            best = max(diag, up, left)
            score[i][j] = best
            back[i][j] = 0 if best == diag else (1 if best == up else 2)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        b = back[i][j] if i > 0 and j > 0 else (1 if i > 0 else 2)
        if b == 0:
            s = sims[(i, j)]
            ops.append(("match" if s >= thr else "sub", i - 1, j - 1, s)); i -= 1; j -= 1
        elif b == 1:
            ops.append(("del", i - 1, None, 0)); i -= 1
        else:
            ops.append(("ins", None, j - 1, 0)); j -= 1
    return ops[::-1]


def group_runs(items):
    """Group consecutive indices into phrase runs."""
    runs, cur = [], []
    for idx, txt in items:
        if cur and idx != cur[-1][0] + 1:
            runs.append(cur); cur = []
        cur.append((idx, txt))
    if cur:
        runs.append(cur)
    return [{"from": r[0][0], "to": r[-1][0], "text": " ".join(t for _, t in r)} for r in runs]


def align_asr(sentences, asr_words):
    S_raw, S_sent = [], []
    for si, s in enumerate(sentences):
        for tok in s.split():
            S_raw.append(tok); S_sent.append(si)
    S = [norm(t) for t in S_raw]
    A = [norm(w["w"]) for w in asr_words]
    ops = nw_align(S, A)
    times = [None] * len(S)
    dels, ins, subs = [], [], []
    for op, i, j, s in ops:
        if op in ("match", "sub") and i is not None:
            if op == "match" or s >= 0.5:
                times[i] = (asr_words[j]["start"], asr_words[j]["end"])
            if op == "sub":
                subs.append({"script": S_raw[i], "spoken": asr_words[j]["w"], "at": asr_words[j]["start"], "similarity": round(s, 2)})
        elif op == "del":
            dels.append((i, S_raw[i]))
        elif op == "ins":
            ins.append((j, asr_words[j]["w"]))
    matched = sum(1 for op in ops if op[0] == "match")
    coverage = matched / max(len(S), 1)
    # interpolate missing times between anchors, weighted by syllables
    k = 0
    while k < len(times):
        if times[k] is not None:
            k += 1; continue
        a = k
        while k < len(times) and times[k] is None:
            k += 1
        left = times[a - 1][1] if a > 0 else (asr_words[0]["start"] if asr_words else 0.0)
        right = times[k][0] if k < len(times) else (asr_words[-1]["end"] if asr_words else left + 1)
        ws = [weight(S_raw[x]) for x in range(a, k)]
        tot = sum(ws) or 1
        span = max(right - left, 0.0)
        t = left
        for x, w in zip(range(a, k), ws):
            d = span * w / tot
            times[x] = (round(t, 3), round(t + d, 3)); t += d
    words = [{"w": S_raw[i], "start": times[i][0], "end": times[i][1], "sentence": S_sent[i]} for i in range(len(S))]
    matched_set = {op[1] for op in ops if op[0] == "match"}
    for i, w in enumerate(words):
        w["matched"] = i in matched_set
    mismatch = {
        "skipped_script_phrases": [dict(r, sentence=S_sent[r["from"]]) for r in group_runs(dels)],
        "ad_libs_not_in_script": [dict(r, at=asr_words[r["from"]]["start"]) for r in group_runs(ins)],
        "substitutions": subs,
    }
    return words, coverage, mismatch


# ------------------------------------------------------------------ energy alignment
def align_energy(sentences, samples, sr):
    pm = pause_map(samples, sr, min_pause=0.12)
    runs = pm["speech"]
    if not runs:
        raise SystemExit("No speech detected in the audio.")
    speech_total = sum(e - s for s, e in runs)

    def wall_to_speech(t):
        acc = 0.0
        for s, e in runs:
            if t <= s:
                return acc
            if t < e:
                return acc + (t - s)
            acc += e - s
        return acc

    def speech_to_wall(x):
        acc = 0.0
        for s, e in runs:
            if acc + (e - s) >= x:
                return s + (x - acc)
            acc += e - s
        return runs[-1][1]

    sw = [sum(weight(t) for t in s.split()) for s in sentences]
    tot = sum(sw)
    expected = []
    c = 0.0
    for w in sw[:-1]:
        c += w; expected.append(speech_total * c / tot)
    pauses = [p for p in pm["pauses"]]
    P = [(wall_to_speech(p["start"]), p) for p in pauses]
    nb = len(expected)
    # DP: assign each boundary to a distinct pause (monotonic) or a 'virtual' cut.
    INF = float("inf")
    J = len(P)
    # dp[b][j] = best cost with boundary b placed at pause j
    dp = [[INF] * (J + 1) for _ in range(nb)]
    bk = [[-1] * (J + 1) for _ in range(nb)]
    scale = speech_total / max(len(sentences), 1)

    def cost(b, j):
        if j == J:  # virtual boundary (no pause found)
            return 3.0
        pos, p = P[j]
        return (abs(pos - expected[b]) / scale) * 2.2 - math.log(max(p["dur"], 0.05) / 0.12) * 0.6

    for b in range(nb):
        for j in range(J + 1):
            c0 = cost(b, j)
            if b == 0:
                dp[b][j] = c0; continue
            best, arg = INF, -1
            for pj in range(J + 1):
                if dp[b - 1][pj] == INF:
                    continue
                if j < J and pj < J and pj >= j:
                    continue
                if j < J and pj == J:
                    pass
                v = dp[b - 1][pj] + c0
                if v < best:
                    best, arg = v, pj
            dp[b][j], bk[b][j] = best, arg
    cuts = []
    if nb:
        j = min(range(J + 1), key=lambda x: dp[nb - 1][x])
        for b in range(nb - 1, -1, -1):
            cuts.append(j); j = bk[b][j]
        cuts = cuts[::-1]
    bounds = []  # wall-clock (end_of_sentence, start_of_next)
    for b, j in enumerate(cuts):
        if j == J or j is None or j < 0:
            t = speech_to_wall(expected[b]); bounds.append((t, t))
        else:
            bounds.append((P[j][1]["start"], P[j][1]["end"]))
    starts = [runs[0][0]] + [b[1] for b in bounds]
    ends = [b[0] for b in bounds] + [runs[-1][1]]
    words = []
    for si, (s, e) in enumerate(zip(starts, ends)):
        toks = sentences[si].split()
        ws = [weight(t) for t in toks]
        a, z = wall_to_speech(s), wall_to_speech(e)
        tw = sum(ws) or 1
        x = a
        for tok, w in zip(toks, ws):
            d = (z - a) * w / tw
            ws_, we_ = speech_to_wall(x + 1e-4), speech_to_wall(x + d - 1e-4)
            ws_, we_ = min(max(ws_, s), e), min(max(we_, s), e)
            words.append({"w": tok, "start": round(ws_, 3), "end": round(max(we_, ws_), 3),
                          "sentence": si, "matched": False})
            x += d
    return words, pm


def snap_to_speech(words, pauses):
    """ASR timestamps often swallow neighbouring silence. Move word edges that fall inside a
    detected pause to the pause edge, so cuts and kinetic text land on real speech."""
    for w in words:
        for p in pauses:
            if p["start"] < w["start"] < p["end"] and w["end"] > p["end"]:
                w["start"] = p["end"]
            if p["start"] < w["end"] < p["end"] and w["start"] < p["start"]:
                w["end"] = p["start"]
    return words


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--words", help="words.json from transcribe_audio.py")
    ap.add_argument("--min-coverage", type=float, default=0.35,
                    help="below this ASR/script coverage, fall back to energy timing")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    script = Path(a.script).read_text(encoding="utf-8")
    sentences = split_sentences(script)
    samples, sr = load_wav_mono(a.audio, 16000)
    duration = len(samples) / sr
    asr = read_json(a.words) if a.words else {"words": [], "backend": "none"}
    method, coverage, mismatch = "energy", None, None
    if asr.get("words"):
        words, coverage, mismatch = align_asr(sentences, asr["words"])
        method = "asr"
        if asr.get("independent_asr_words"):
            # forced alignment always 'matches' by construction; judge fidelity on the free transcript
            _, coverage, mismatch = align_asr(sentences, asr["independent_asr_words"])
            method = "asr(forced)"
        if coverage < a.min_coverage:
            print(f"ASR/script coverage {coverage:.0%} is below {a.min_coverage:.0%}: using energy timing; "
                  "keeping mismatch report.", file=sys.stderr)
            words, _ = align_energy(sentences, samples, sr)
            method = "energy(asr-low-coverage)"
    else:
        words, _ = align_energy(sentences, samples, sr)
    pm = pause_map(samples, sr, min_pause=0.12)
    if method.startswith("asr"):
        words = snap_to_speech(words, pm["pauses"])

    sents = []
    for si, s in enumerate(sentences):
        ws = [w for w in words if w["sentence"] == si]
        spoken_ratio = (sum(1 for w in ws if w["matched"]) / len(ws)) if method == "asr" else None
        sents.append({"i": si, "text": s, "start": ws[0]["start"], "end": ws[-1]["end"],
                      "spoken_ratio": None if spoken_ratio is None else round(spoken_ratio, 2),
                      "not_spoken": bool(spoken_ratio is not None and spoken_ratio < 0.3 and len(ws) >= 3),
                      "words": [{k: w[k] for k in ("w", "start", "end", "matched")} for w in ws]})
    # Boundary repair (ASR paths): (1) a sentence whose first words were misheard starts at the
    # speech onset after the previous pause, not at an interpolated guess; (2) an ad-lib spoken
    # right before a sentence belongs to that sentence (the cut must precede it).
    if method.startswith("asr"):
        def prev_spoken_end(k):
            for j in range(k - 1, -1, -1):
                if not sents[j]["not_spoken"]:
                    return sents[j]["end"]
            return 0.0
        for k, snt in enumerate(sents):
            if snt["not_spoken"]:
                continue
            prev_end = prev_spoken_end(k)
            first_m = next((w for w in snt["words"] if w["matched"]), None)
            if first_m and first_m is not snt["words"][0]:
                onset = max([p["end"] for p in pm["pauses"] if prev_end - 0.05 <= p["end"] <= first_m["start"] + 0.05] or [snt["start"]])
                snt["start"] = round(min(onset, first_m["start"]), 3)
                snt["words"][0]["start"] = snt["start"]
        for ad in (mismatch or {}).get("ad_libs_not_in_script", []):
            src = asr.get("independent_asr_words") or asr.get("words")
            a0, a1 = src[ad["from"]]["start"], src[ad["to"]]["end"]
            for k, snt in enumerate(sents):
                prev_end = prev_spoken_end(k)
                if not snt["not_spoken"] and prev_end <= a0 and 0 <= snt["start"] - a1 <= 0.4:
                    snt["start"] = round(a0, 3)
                    snt["words"][0]["start"] = snt["start"]
                    snt.setdefault("ad_lib_prefix", ad["text"])
        for k, snt in enumerate(sents):  # unspoken sentences collapse to zero length at the next onset
            if snt["not_spoken"]:
                nxt = next((x["start"] for x in sents[k + 1:] if not x["not_spoken"]), snt["end"])
                snt["start"] = snt["end"] = nxt
                for w in snt["words"]:
                    w["start"] = w["end"] = nxt
    transitions = []
    for x, y in zip(sents, sents[1:]):
        gap = round(y["start"] - x["end"], 3)
        transitions.append({"t": round((x["end"] + y["start"]) / 2, 3), "after_sentence": x["i"], "pause": gap,
                            "kind": "sentence", "strength": "strong" if gap >= 0.45 else "medium" if gap >= 0.2 else "weak"})
    for p in pm["pauses"]:
        if p["dur"] >= 0.3 and not any(abs(p["start"] - (s["end"])) < 0.15 for s in sents):
            transitions.append({"t": round((p["start"] + p["end"]) / 2, 3), "pause": p["dur"], "kind": "phrase", "strength": "beat"})
    transitions.sort(key=lambda t: t["t"])

    if method.startswith("asr"):
        ok_cov = 0.7 if method == "asr(forced)" else 0.85  # forced path: free decode is only a noisy witness
        if coverage >= ok_cov and not any(s["not_spoken"] for s in sents):
            guidance = "Recording follows the script. Use script wording on screen; timing from audio."
        elif coverage >= 0.5:
            guidance = ("Partial match: the speaker skipped or changed some phrases. Captions must use what was SPOKEN; "
                        "do not put skipped claims on screen as if narrated. Review mismatch list.")
        else:
            guidance = "Major mismatch: script and recording differ. Treat the transcript as the narrative and confirm with the user."
    else:
        guidance = ("Energy alignment (no ASR words): sentence/phrase boundaries snap to real pauses; word timing inside a "
                    "sentence is approximate. Preview kinetic-typography sync; add an ASR key for word-accurate timing.")
    out = {
        "method": method, "asr_backend": asr.get("backend"), "coverage": None if coverage is None else round(coverage, 3),
        "duration": round(duration, 3), "voice_start": sents[0]["start"], "voice_end": sents[-1]["end"],
        "sentences": sents, "transitions": transitions, "pauses": pm["pauses"], "mismatch": mismatch, "guidance": guidance,
    }
    ns = [s["i"] for s in sents if s["not_spoken"]]
    if ns:
        out["not_spoken_sentences"] = ns
        out["guidance"] += f" Sentences {ns} were NOT spoken: remove them from the scene plan or ask for a re-record."
    write_json(a.out, out)
    print(f"method={method} coverage={out['coverage']} sentences={len(sents)} duration={duration:.2f}s")
    for s in sents:
        print(f"  [{fmt_ts(s['start'])} - {fmt_ts(s['end'])}] {s['text'][:80]}")
    print(f"Guidance: {out['guidance']}")
    if mismatch:
        for k, v in mismatch.items():
            if v:
                print(f"  {k}: {len(v)} -> {[x.get('text') or x.get('script') for x in v][:6]}")


if __name__ == "__main__":
    main()
