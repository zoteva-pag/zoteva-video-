#!/usr/bin/env python3
"""Render a project: stage assets into Remotion, render preview stills / preview video /
final video per aspect ratio, mix audio, mux, and (optionally) run QC.

Project folder layout (created by the workflow):
  project/
    scene_plan.json  timeline.json  voice.wav  [music.wav]  media/ (blender frames, captures)

Modes:
  stills   full-resolution frames at each scene's busiest moment (+ any --frames-list)
  preview  half-scale video (fast) with the real mix, for timing review
  final    full quality; one file per aspect

Usage:
  render_video.py PROJECT --mode stills
  render_video.py PROJECT --mode preview --aspect 16:9
  render_video.py PROJECT --mode final --aspect 16:9 9:16 1:1 [--codec h265] [--validate]
Env: REMOTION_CHROME=/path/to/chrome (optional; otherwise Remotion downloads Chrome Headless Shell)
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SKILL_ROOT, die, need, read_json, run, write_json  # noqa: E402

ENGINE = SKILL_ROOT / "remotion"
ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def sync_tree(src: Path, dst: Path):
    """Copy files that are new or changed (cheap re-runs for big PNG sequences)."""
    for p in src.rglob("*"):
        if p.is_dir():
            continue
        q = dst / p.relative_to(src)
        if q.exists() and q.stat().st_size == p.stat().st_size and q.stat().st_mtime >= p.stat().st_mtime:
            continue
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, q)


def stage(project: Path, tl: dict) -> tuple[str, dict]:
    name = project.name
    pub = ENGINE / "public"
    pdst = pub / "projects" / name
    pdst.mkdir(parents=True, exist_ok=True)
    voice = project / tl["voice"]["src"]
    if voice.exists():
        shutil.copy2(voice, pdst / voice.name)
    if (project / "media").exists():
        sync_tree(project / "media", pdst / "media")
    product = tl.get("product", "hello-wokil")
    prod_dir = SKILL_ROOT / "products" / product
    if not prod_dir.exists():
        die(f"product profile '{product}' not found in {SKILL_ROOT/'products'}")
    sync_tree(prod_dir, pub / "products" / product)
    brand = read_json(prod_dir / "brand.json") if (prod_dir / "brand.json").exists() else {}
    if brand.get("logo") and not brand["logo"].startswith("products/"):
        brand["logo"] = f"products/{product}/{brand['logo']}"
    return f"projects/{name}", brand


def node_render(props_path: Path, extra: list[str]):
    need("node", "Install Node.js 18+.")
    if not (ENGINE / "node_modules").exists():
        print("Installing Remotion engine dependencies (first run)...")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=ENGINE, check=True)
    cmd = ["node", str(ENGINE / "render.mjs"), "--props", str(props_path), *extra]
    print("$", " ".join(cmd))
    res = subprocess.run(cmd, cwd=ENGINE)
    if res.returncode != 0:
        die("Remotion render failed (see log above).")


def key_frames(tl) -> list[int]:
    """Most information-dense moment of each scene: ~70% through (after entrances settle)."""
    out = []
    for s in tl["scenes"]:
        out.append(int(s["from"] + s["durationInFrames"] * 0.7))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--mode", choices=["stills", "preview", "final"], default="preview")
    ap.add_argument("--aspect", nargs="+", default=["16:9"], choices=list(ASPECTS))
    ap.add_argument("--codec", choices=["h264", "h265"], default="h264")
    ap.add_argument("--frames-list", default="", help="extra still frames, comma separated")
    ap.add_argument("--frames", help="render only a frame range, e.g. 300-450 (debugging one scene)")
    ap.add_argument("--music", help="music file (default: project/music.wav if present)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--denoise", action="store_true")
    ap.add_argument("--captions", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--concurrency", type=int)
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--thumbnail", action="store_true", help="also export a JPG thumbnail per aspect")
    a = ap.parse_args()
    project = Path(a.project).resolve()
    tl = read_json(project / "timeline.json")
    if a.captions != "auto":
        tl["captions"]["enabled"] = a.captions == "on"
    base, brand = stage(project, tl)
    out_dir = project / "renders"
    out_dir.mkdir(exist_ok=True)

    # ---- audio mix (shared by every aspect)
    mix = project / "mix.wav"
    if a.mode != "stills":
        music = None if a.no_music else (a.music or (str(project / "music.wav") if (project / "music.wav").exists() else None))
        cmd = [sys.executable, str(SKILL_ROOT / "scripts/mix_audio.py"), "--timeline", str(project / "timeline.json"),
               "--voice", str(project / tl["voice"]["src"]), "--sfx-dir", str(SKILL_ROOT / "assets/sfx"),
               "--out", str(mix), "--target", str(a.target_lufs)]
        if music:
            cmd += ["--music", music]
        if a.denoise:
            cmd.append("--denoise")
        subprocess.run(cmd, check=True)

    for asp in a.aspect:
        W, H = ASPECTS[asp]
        tag = asp.replace(":", "x")
        props = {"timeline": tl, "brand": brand, "assetsBase": base, "width": W, "height": H}
        props_path = project / f".props_{tag}.json"
        write_json(props_path, props)
        if a.mode == "stills":
            frames = key_frames(tl) + [int(x) for x in a.frames_list.split(",") if x.strip()]
            node_render(props_path, ["--stills", ",".join(map(str, frames)), "--stills-dir", str(out_dir / f"stills_{tag}")])
            continue
        silent = out_dir / f".silent_{tag}.mp4"
        extra = ["--out", str(silent), "--muted", "--codec", a.codec]
        if a.mode == "preview":
            extra += ["--scale", "0.5", "--preset", "veryfast", "--crf", "23"]
        else:
            extra += ["--preset", "medium", "--crf", "16" if a.codec == "h264" else "20"]
        if a.frames:
            extra += ["--frames", a.frames]
        if a.concurrency:
            extra += ["--concurrency", str(a.concurrency)]
        node_render(props_path, extra)
        final = out_dir / f"{project.name}_{tag}_{a.mode}.mp4"
        tmp = final.with_suffix(".tmp.mp4")
        tagv = ["-tag:v", "hvc1"] if a.codec == "h265" else []
        run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-i", str(mix), "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", *tagv, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart",
             *(["-shortest"] if a.frames else []), str(tmp)])
        os.replace(tmp, final)
        silent.unlink(missing_ok=True)
        print(f"==> {final}")
        if a.thumbnail:
            th = out_dir / f"{project.name}_{tag}_thumb.jpg"
            t = tl.get("thumbnail_time", tl["scenes"][0]["end"] * 0.8)
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(final), "-frames:v", "1", "-q:v", "2", str(th)])
            print(f"==> {th}")
        if a.validate and a.mode == "final":
            subprocess.run([sys.executable, str(SKILL_ROOT / "scripts/validate_video.py"), str(final), "--timeline",
                            str(project / "timeline.json"), "--voice", str(project / tl["voice"]["src"]), "--aspect", asp,
                            "--target-lufs", str(a.target_lufs), "--report", str(out_dir / f"qc_{tag}.json"),
                            "--sheet", str(out_dir / f"contact_{tag}.jpg")])


if __name__ == "__main__":
    main()
