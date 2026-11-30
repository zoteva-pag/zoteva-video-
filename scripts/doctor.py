#!/usr/bin/env python3
"""Check that this machine is ready to produce videos (Windows, macOS, Linux).

Reports: Python packages, Node/npm, FFmpeg, Remotion deps, Blender (+ path), NVIDIA GPU
(name, VRAM, driver via nvidia-smi), ElevenLabs key present (value never printed), free disk
space on the skill drive and the projects drive.

Usage:  python scripts/doctor.py [--projects D:\\HelloWokil-Videos]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OK, WARN, BAD = "OK  ", "WARN", "FAIL"


def line(status, name, detail):
    print(f"[{status}] {name:<22} {detail}")


def find_blender():
    env = os.environ.get("BLENDER")
    if env and Path(env).exists():
        return env
    w = shutil.which("blender")
    if w:
        return w
    if os.name == "nt":  # winget/installer default locations
        for base in [Path(r"D:\Apps"), Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation", Path(r"D:\Program Files\Blender Foundation")]:
            if base.exists():
                hits = sorted(base.rglob("blender.exe"), reverse=True)
                if hits:
                    return str(hits[0])
    return None


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projects", default=None, help="folder where video projects will live (e.g. D:\\HelloWokil-Videos)")
    a = ap.parse_args()
    print(f"Zoteva Video Studio — system check ({sys.platform})\n")
    for mod in ["numpy", "scipy", "soundfile", "PIL", "rapidfuzz"]:
        line(OK if importlib.util.find_spec(mod) else BAD, f"python:{mod}", "installed" if importlib.util.find_spec(mod) else "python -m pip install numpy scipy soundfile pillow rapidfuzz")
    line(OK if importlib.util.find_spec("pocketsphinx") else WARN, "python:pocketsphinx", "installed" if importlib.util.find_spec("pocketsphinx") else "optional (English-only offline aligner); not needed with ElevenLabs")
    for tool in ["node", "npm", "ffmpeg", "ffprobe"]:
        p = shutil.which(tool)
        ver = run([p, "-version" if tool.startswith("ff") else "--version"]).splitlines()[0][:60] if p else ""
        line(OK if p else BAD, tool, ver or "not found on PATH")
    nm = ROOT / "remotion" / "node_modules"
    line(OK if nm.exists() else BAD, "remotion deps", "installed" if nm.exists() else f"run: cd \"{ROOT / 'remotion'}\" && npm install")
    b = find_blender()
    if b:
        line(OK, "blender", b)
        if not os.environ.get("BLENDER") and not shutil.which("blender"):
            print(f"         -> set it once:  setx BLENDER \"{b}\"" if os.name == "nt" else f"         -> export BLENDER=\"{b}\"")
    else:
        line(WARN, "blender", "not found (needed only for 3D shots)")
    smi = shutil.which("nvidia-smi")
    if smi:
        out = run([smi, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"])
        line(OK if out else WARN, "nvidia gpu", out or "nvidia-smi present but returned nothing")
    else:
        line(WARN, "nvidia gpu", "nvidia-smi not found (Blender will use CPU)")
    line(OK if os.environ.get("ELEVENLABS_API_KEY") else WARN, "ELEVENLABS_API_KEY", "set" if os.environ.get("ELEVENLABS_API_KEY") else "not set (Nepali word timing will use energy alignment)")
    line(OK if os.environ.get("ELEVENLABS_VOICE_ID") else WARN, "ELEVENLABS_VOICE_ID", "set" if os.environ.get("ELEVENLABS_VOICE_ID") else "not set (pass --voice-id; list: python scripts/elevenlabs_tts.py --list-voices)")
    drives = {ROOT.anchor or "/": "skill"}
    if a.projects:
        drives[Path(a.projects).anchor or "/"] = "projects"
    for d, role in drives.items():
        try:
            free = shutil.disk_usage(d).free / 1e9
            line(OK if free > 15 else WARN if free > 5 else BAD, f"disk {d} ({role})", f"{free:.1f} GB free (15+ GB recommended)")
        except Exception as e:
            line(WARN, f"disk {d}", str(e))
    print("\nFix every FAIL; WARN items only limit optional features.")


if __name__ == "__main__":
    main()
