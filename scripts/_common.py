"""Shared helpers for the Zoteva video studio scripts (stdlib + numpy only)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent


def die(msg: str, code: int = 1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def need(binary: str, hint: str = "") -> str:
    path = shutil.which(binary)
    if not path:
        die(f"'{binary}' not found on PATH. {hint}".strip())
    return path


def run(cmd: list[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=capture, text=True)
    if check and res.returncode != 0:
        die(f"command failed ({res.returncode}): {' '.join(cmd)}\n{(res.stderr or '')[-3000:]}")
    return res


def ffprobe_json(path: str | Path) -> dict:
    need("ffprobe", "Install FFmpeg (https://ffmpeg.org).")
    res = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    return json.loads(res.stdout)


def load_wav_mono(path: str | Path, sr: int = 16000):
    """Decode any audio/video file to mono float32 PCM at `sr` via ffmpeg."""
    import numpy as np

    need("ffmpeg")
    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
    )
    if res.returncode != 0:
        die(f"ffmpeg could not decode {path}: {res.stderr.decode()[-500:]}")
    return np.frombuffer(res.stdout, dtype=np.float32), sr


def write_json(path: str | Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fmt_ts(sec: float) -> str:
    m, s = divmod(max(sec, 0.0), 60)
    return f"{int(m):02d}:{s:06.3f}"
