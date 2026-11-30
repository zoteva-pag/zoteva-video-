#!/usr/bin/env python3
"""Turn alignment.json + a creative scene_plan.json into a frame-accurate timeline.json
that the Remotion engine renders. The voice is placed once, untouched (no speed change,
no cuts); every scene boundary is derived from the real speech timing.

Cut rule: a scene starts LEAD seconds before its first spoken word (visual leads voice),
but never before the previous sentence has finished. First scene starts at frame 0; last
scene holds TAIL seconds after the voice ends (end card / music resolve).

Scene plan schema: see templates/scene-plan.example.json
Anchors: "anchors": {"name": "spoken phrase"} -> frame (relative to scene) when the phrase starts.
SFX "at": "start" | "end" | "anchor:<name>" | "+<seconds from scene start>" | "word:<text>"

Usage:
  generate_timeline.py --plan scene_plan.json --alignment alignment.json --out timeline.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SKILL_ROOT, die, read_json, write_json, fmt_ts  # noqa: E402
from align_script import norm  # noqa: E402

TRANSITION_FRAMES = {"cut": 0, "fade": 14, "slide-up": 16, "slide-left": 16, "wipe": 18, "zoom-through": 16,
                     "paper": 18, "blur": 14, "iris": 18}
ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def find_phrase(words, phrase):
    target = [norm(t) for t in phrase.split() if norm(t)]
    toks = [norm(w["w"]) for w in words]
    for i in range(len(toks) - len(target) + 1):
        if toks[i:i + len(target)] == target:
            return i
    # loose: first token only
    for i, t in enumerate(toks):
        if target and t.startswith(target[0][:4]):
            return i
    return None


def build_captions(words, delay, max_chars):
    lines, cur = [], []
    for w in words:
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        brk = w["w"].endswith((".", "!", "?", "।", ",", ";", ":")) and len(text) > max_chars * 0.45
        if len(text) >= max_chars or brk:
            if len(text) > max_chars and len(cur) > 1:
                last = cur.pop(); lines.append(cur); cur = [last]
            else:
                lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:
        out.append({"text": " ".join(x["w"] for x in ln), "start": round(ln[0]["start"] + delay, 3),
                    "end": round(ln[-1]["end"] + delay, 3),
                    "words": [{"w": x["w"], "start": round(x["start"] + delay, 3), "end": round(x["end"] + delay, 3)} for x in ln]})
    for a, b in zip(out, out[1:]):  # hold a caption until the next one if the gap is short
        if b["start"] - a["end"] < 0.6:
            a["end"] = b["start"]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--alignment", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = read_json(a.plan)
    al = read_json(a.alignment)
    fps = int(plan.get("format", {}).get("fps", 30))
    audio = plan.get("audio", {})
    delay = float(audio.get("voice_delay", 0.5))
    tail = float(audio.get("tail", 2.0))
    lead = float(plan.get("format", {}).get("visual_lead", 0.2))
    sents = al["sentences"]
    n = len(sents)
    covered = []
    for sc in plan["scenes"]:
        if "sentences" in sc:
            covered += list(range(sc["sentences"][0], sc["sentences"][-1] + 1))
    missing = sorted(set(range(n)) - set(covered))
    if missing:
        die(f"Scene plan does not cover sentence(s) {missing}: " + " | ".join(sents[i]["text"] for i in missing))
    if covered != sorted(covered) or len(covered) != len(set(covered)):
        die("Scenes must cover sentences in order without overlap.")

    ns = set(al.get("not_spoken_sentences", []))
    for sc in plan["scenes"]:
        if "sentences" in sc:
            rng = set(range(sc["sentences"][0], sc["sentences"][-1] + 1))
            if rng and rng <= ns:
                die(f"scene '{sc['id']}' covers only sentence(s) {sorted(rng)} that were not spoken in the recording. "
                    "Drop the scene (fold its visual into a neighbour) or get a re-record.")
    max_d = float(plan.get("format", {}).get("max_duration", 60))
    if al["duration"] + 0.2 > max_d:
        die(f"The recording is {al['duration']:.1f}s but the limit is {max_d:.0f}s. The voice is never cut or sped up: "
            f"ask for a shorter recording, or set format.max_duration higher if the user approves a longer video.")
    if al["duration"] + delay + tail > max_d:  # fit the frame: shrink lead-in/tail, never the voice
        spare = max_d - al["duration"]
        delay = min(delay, max(0.2, spare * 0.25))
        tail = max(0.0, spare - delay)
        print(f"note: lead-in/tail shortened to {delay:.2f}s/{tail:.2f}s to stay within {max_d:.0f}s")
    total = al["duration"] + delay + tail
    total_frames = int(round(total * fps))
    # compute cut times
    cuts = []
    for k, sc in enumerate(plan["scenes"]):
        if k == 0:
            cuts.append(0.0); continue
        if "sentences" in sc:
            s0 = sc["sentences"][0]
            t = sents[s0]["start"] - lead
            if s0 > 0:
                t = max(t, sents[s0 - 1]["end"] + 0.05)
            cuts.append(t + delay)
        elif "at" in sc:  # explicit time-based scene (e.g. end card after voice)
            at = sc["at"]
            cuts.append(al["voice_end"] + delay + float(at[len("voice_end"):] or 0) if str(at).startswith("voice_end") else float(at))
        else:
            die(f"scene {sc.get('id')} needs 'sentences' or 'at'")
    cut_frames = [int(round(c * fps)) for c in cuts] + [total_frames]
    scenes, sfx, warnings = [], [], []
    prev_type, prev_trans, trans_run = None, None, 0
    for k, sc in enumerate(plan["scenes"]):
        f0, f1 = cut_frames[k], cut_frames[k + 1]
        dur = f1 - f0
        if dur < fps * 1.0:
            warnings.append(f"scene '{sc['id']}' is only {dur/fps:.2f}s — merge it or use a cut-only beat.")
        beats = len(sc.get("anchors") or {}) + (len(sc["camera"]) - 1 if isinstance(sc.get("camera"), list) else 0)
        if dur / (beats + 1) > fps * 6 and sc.get("type") not in ("BlenderClip", "VideoClip"):
            warnings.append(f"scene '{sc['id']}' holds {dur/fps:.1f}s with {beats} internal beat(s) — add an anchor-driven beat or camera move.")
        sw = [w for i in (range(sc["sentences"][0], sc["sentences"][-1] + 1) if "sentences" in sc else []) for w in sents[i]["words"]]
        start_s = f0 / fps
        rel = lambda t: int(round((t + delay - start_s) * fps))
        words = [{"text": w["w"], "from": rel(w["start"]), "to": rel(w["end"])} for w in sw]
        anchors = {}
        for name, phrase in (sc.get("anchors") or {}).items():
            idx = find_phrase(sw, phrase)
            if idx is None:
                warnings.append(f"anchor '{name}' phrase '{phrase}' not found in scene '{sc['id']}'; using scene midpoint")
                anchors[name] = dur // 2
            else:
                anchors[name] = rel(sw[idx]["start"])
        trans = sc.get("transition", "fade" if k else "cut")
        tf = TRANSITION_FRAMES.get(trans, 14) if k else 0
        trans_run = trans_run + 1 if trans == prev_trans else 1
        if trans_run >= 3 and trans != "cut":
            warnings.append(f"transition '{trans}' used {trans_run}x in a row at '{sc['id']}' — vary it.")
        if prev_type == sc["type"] and sc["type"] not in ("KineticHeadline",):
            warnings.append(f"two consecutive '{sc['type']}' scenes ('{sc['id']}') — consider a different visual.")
        prev_type, prev_trans = sc["type"], trans
        for fx in sc.get("sfx", []):
            at = str(fx.get("at", "start"))
            if at == "start":
                t = f0 - tf // 2
            elif at == "end":
                t = f1
            elif at.startswith("anchor:"):
                t = f0 + anchors.get(at[7:], 0)
            elif at.startswith("word:"):
                idx = find_phrase(sw, at[5:])
                t = f0 + (rel(sw[idx]["start"]) if idx is not None else 0)
            elif at.startswith("+"):
                t = f0 + int(round(float(at[1:]) * fps))
            else:
                t = int(round(float(at) * fps))
            sfx.append({"name": fx["name"], "time": round(max(t, 0) / fps + float(fx.get("offset", 0)), 3),
                        "gain_db": float(fx.get("gain_db", -14)), "scene": sc["id"]})
        scenes.append({
            "id": sc["id"], "type": sc["type"], "from": f0, "durationInFrames": dur,
            "transition": trans, "transitionFrames": tf, "camera": sc.get("camera", "static"),
            "theme": sc.get("theme", "dark"), "props": sc.get("props", {}), "anchors": anchors, "words": words,
            "voiceover": " ".join(sents[i]["text"] for i in range(sc["sentences"][0], sc["sentences"][-1] + 1)) if "sentences" in sc else "",
            "start": round(start_s, 3), "end": round(f1 / fps, 3),
        })
    all_words = [w for s in sents for w in s["words"]]
    cap_cfg = plan.get("captions", {})
    timeline = {
        "version": 1,
        "project": plan.get("project", "video"),
        "product": plan.get("product", "hello-wokil"),
        "fps": fps,
        "durationInFrames": total_frames,
        "duration": round(total, 3),
        "language": plan.get("language", "en"),
        "voice": {"src": audio.get("voice", "voice.wav"), "delay": delay, "duration": al["duration"]},
        "music": audio.get("music"),
        "sfx": sfx,
        "scenes": scenes,
        "captions": {"enabled": bool(cap_cfg.get("enabled", False)), "style": cap_cfg.get("style", "clean"),
                     "landscape": build_captions(all_words, delay, int(cap_cfg.get("max_chars", 42))),
                     "portrait": build_captions(all_words, delay, int(cap_cfg.get("max_chars_portrait", 24)))},
        "alignment_method": al.get("method"),
        "warnings": warnings,
    }
    write_json(a.out, timeline)
    print(f"timeline: {len(scenes)} scenes, {total:.2f}s, {total_frames} frames @ {fps}fps -> {a.out}")
    for s in scenes:
        print(f"  {s['id']:<14} {s['type']:<16} {fmt_ts(s['start'])} -> {fmt_ts(s['end'])}  ({s['durationInFrames']/fps:.2f}s, in:{s['transition']})")
    for w in warnings:
        print(f"  WARNING: {w}")


if __name__ == "__main__":
    main()
