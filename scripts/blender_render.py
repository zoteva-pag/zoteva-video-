#!/usr/bin/env python3
"""Render a procedural Blender scene headlessly into a project's media folder.

  blender_render.py SCENE --project PROJECT --name clip_name [--param key=value ...]
                    [--still FRAME] [--preview-mp4]

SCENE: a file in blender/scenes/ (scales_of_justice, law_library, ...).
Output: PROJECT/media/<name>/frame_0001.png ... (+ preview.mp4). Reference it in the
scene plan as {"type": "BlenderClip", "props": {"dir": "media/<name>", "frames": N}}.

Blender is located via $BLENDER or PATH. Rendering uses Cycles (GPU automatically when
available, else CPU) with OpenImageDenoise. Quick quality knobs: samples=, resolution_percentage=.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SKILL_ROOT, die, run  # noqa: E402


def parse_val(v: str):
    try:
        return json.loads(v)
    except Exception:
        return v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene")
    ap.add_argument("--project", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--param", action="append", default=[], help="key=value (JSON values allowed)")
    ap.add_argument("--still", type=int, help="render a single test frame only")
    ap.add_argument("--preview-mp4", action="store_true")
    a = ap.parse_args()
    from doctor import find_blender  # also searches Windows install folders (Program Files, D:\\Apps)
    blender = find_blender()
    if not blender:
        die("Blender not found. Install Blender 4.2 LTS+ (blender.org) and/or set BLENDER=/path/to/blender.")
    script = SKILL_ROOT / "blender" / "scenes" / f"{a.scene}.py"
    if not script.exists():
        die(f"unknown scene {a.scene}; available: {[p.stem for p in (SKILL_ROOT/'blender'/'scenes').glob('*.py')]}")
    out = Path(a.project).resolve() / "media" / a.name
    out.mkdir(parents=True, exist_ok=True)
    params = {k: parse_val(v) for k, v in (p.split("=", 1) for p in a.param)}
    params["out"] = str(out)
    if a.still:
        params["still_frame"] = a.still
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(params, fh)
        pfile = fh.name
    t0 = time.time()
    cmd = [blender, "-b", "--factory-startup", "-noaudio", "-P", str(script), "--", pfile]
    print("$", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True)
    log = out / "blender.log"
    log.write_text(res.stdout + "\n" + res.stderr)
    if res.returncode != 0 or "Error" in res.stderr[-2000:] and not list(out.glob("*.png")):
        die(f"Blender failed (see {log}):\n{res.stderr[-1500:]}")
    frames = sorted(out.glob("frame_*.png"))
    print(f"rendered {len(frames) if not a.still else 1} frame(s) in {time.time()-t0:.1f}s -> {out}")
    if a.preview_mp4 and frames:
        fps = params.get("fps", 30)
        run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(out / "frame_%04d.png"), "-c:v", "libx264",
             "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-crf", "18", "-pix_fmt", "yuv420p", str(out / "preview.mp4")])
        print(f"preview -> {out/'preview.mp4'}")
    meta = {"scene": a.scene, "params": params, "frames": len(frames), "dir": f"media/{a.name}"}
    (out / "clip.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
