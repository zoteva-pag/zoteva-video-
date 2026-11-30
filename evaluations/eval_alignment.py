#!/usr/bin/env python3
"""Score an alignment.json against ground-truth sentence timings (from synth_voice.py --truth).
Truth sentences are matched to aligned sentences by text similarity, so a skipped sentence in
the recording shows up as 'not spoken' instead of corrupting the metrics.

Usage: eval_alignment.py alignment.json truth.json
"""
import json
import sys
from difflib import SequenceMatcher
from statistics import mean

al = json.load(open(sys.argv[1], encoding="utf-8"))
tr = json.load(open(sys.argv[2], encoding="utf-8"))
errs_s, errs_e, rows = [], [], []
for t in tr:
    best = max(al["sentences"], key=lambda s: SequenceMatcher(None, s["text"].lower(), t["text"].lower()).ratio())
    sim = SequenceMatcher(None, best["text"].lower(), t["text"].lower()).ratio()
    if sim < 0.6:
        rows.append((t["text"][:42], "no matching script sentence", "", ""))
        continue
    ds, de = best["start"] - t["start"], best["end"] - t["end"]
    errs_s.append(abs(ds)); errs_e.append(abs(de))
    rows.append((t["text"][:42], f"{t['start']:.2f}-{t['end']:.2f}", f"{best['start']:.2f}-{best['end']:.2f}", f"{ds*1000:+.0f}/{de*1000:+.0f} ms"))
for r in rows:
    print(f"  {r[0]:<44} truth {r[1]:<13} aligned {r[2]:<13} Δ {r[3]}")
print(f"method={al['method']} sentences={len(errs_s)} start MAE={mean(errs_s)*1000:.0f} ms (max {max(errs_s)*1000:.0f}) "
      f"end MAE={mean(errs_e)*1000:.0f} ms (max {max(errs_e)*1000:.0f})")
