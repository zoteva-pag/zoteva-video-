#!/usr/bin/env python3
"""Render a human-readable storyboard (Markdown) from scene_plan.json + timeline.json.

Each row has: scene number, start/end, exact voiceover, visual, animation, camera,
assets, sound effects, transition, production technology. It also runs pacing and
coverage checks so weak spots are visible before anything is rendered.

Usage:
  generate_storyboard.py --plan scene_plan.json --timeline timeline.json --out storyboard.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import read_json, fmt_ts  # noqa: E402

TECH = {"BlenderClip": "Blender (Cycles) → PNG seq → Remotion", "VideoClip": "Footage → Remotion",
        "Screenshot": "Real capture → Remotion"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan, tl = read_json(a.plan), read_json(a.timeline)
    by_id = {s["id"]: s for s in plan["scenes"]}
    fps = tl["fps"]
    L = []
    L.append(f"# Storyboard — {plan.get('title', tl['project'])}\n")
    cd = plan.get("creative", {})
    if cd:
        L.append("## Creative direction\n")
        for k in ("concept", "audience", "tone", "visual_language", "motion_language", "color", "typography", "music", "story_arc"):
            if cd.get(k):
                L.append(f"- **{k.replace('_', ' ').title()}:** {cd[k]}")
        L.append("")
    L.append(f"**Duration:** {tl['duration']:.2f}s · **FPS:** {fps} · **Scenes:** {len(tl['scenes'])} · "
             f"**Alignment:** {tl.get('alignment_method')} · **Voice offset:** {tl['voice']['delay']}s\n")
    L.append("## Scenes\n")
    for i, s in enumerate(tl["scenes"], 1):
        p = by_id[s["id"]]
        sb = p.get("storyboard", {})
        fx = [f"{x['name']} @ {fmt_ts(x['time'])} ({x['gain_db']:+.0f} dB)" for x in tl["sfx"] if x["scene"] == s["id"]]
        L.append(f"### {i}. {s['id']}  `{fmt_ts(s['start'])} → {fmt_ts(s['end'])}`  ({s['durationInFrames']/fps:.2f}s)\n")
        L.append(f"| Field | Detail |\n|---|---|")
        rows = [
            ("Voiceover", f"“{s['voiceover']}”" if s["voiceover"] else "— (no narration)"),
            ("Visual", sb.get("visual", "")),
            ("Animation", sb.get("animation", "")),
            ("Camera", sb.get("camera", s["camera"])),
            ("Assets", ", ".join(sb.get("assets", [])) or "—"),
            ("Sound effects", "; ".join(fx) or "—"),
            ("Transition in", f"{s['transition']} ({s['transitionFrames']} f)"),
            ("Technology", sb.get("tech") or TECH.get(s["type"], f"Remotion · {s['type']}")),
            ("Sync anchors", ", ".join(f"{k} @ +{v/fps:.2f}s" for k, v in s["anchors"].items()) or "—"),
        ]
        for k, v in rows:
            L.append(f"| {k} | {str(v).replace('|', '/')} |")
        L.append("")
    L.append("## Pre-render checks\n")
    if tl.get("warnings"):
        for w in tl["warnings"]:
            L.append(f"- ⚠️ {w}")
    else:
        L.append("- ✅ Pacing, coverage and transition variety checks passed.")
    types = [s["type"] for s in tl["scenes"]]
    L.append(f"- Scene types used: {', '.join(dict.fromkeys(types))}")
    trans = [s["transition"] for s in tl["scenes"][1:]]
    L.append(f"- Transitions: {', '.join(f'{t}×{trans.count(t)}' for t in dict.fromkeys(trans))}")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"storyboard -> {a.out}")


if __name__ == "__main__":
    main()
