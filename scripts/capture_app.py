#!/usr/bin/env python3
"""Record crisp, scripted screen captures of a web app (e.g. app.hellowokil.com Niti AI) for videos.

Two steps:
  1) login  — opens a real browser window; YOU sign in by hand (Claude never types passwords).
              The session is kept in a private browser profile on this computer only.
  2) record — replays a flow (click, type, wait for the AI answer, scroll) and captures every
              painted frame via Chrome's screencast (JPEG q92), then builds a constant-30fps MP4.
              A visible cursor and smooth mouse moves are added; names/client data can be blurred.

  python scripts/capture_app.py login  [--url https://app.hellowokil.com]
  python scripts/capture_app.py record --flow flow.json --out PROJECT/media/niti.mp4 [--width 1600 --height 900]

flow.json example (see templates/capture-flow.example.json):
  {"url": "https://app.hellowokil.com",
   "redact_text": ["Ayush"],                 # blurred wherever it appears (names, client parties)
   "blur": [".avatar"],                      # CSS selectors to blur
   "steps": [
     {"click": "text=नीति AI"}, {"wait": 1.5},
     {"type": {"selector": "textarea", "text": "जग्गा खिचोला सम्बन्धी नजिर खोज", "cps": 14}},
     {"mark": "asked"}, {"press": "Enter"},
     {"wait_for": "text=ने.का.प.", "timeout": 90}, {"mark": "answer"}, {"wait": 3},
     {"scroll": 500, "duration": 2.0}, {"wait": 2}]}
Outputs: niti.mp4 + niti.marks.json (seconds of each "mark", for anchoring scenes).

Requires: pip install playwright ; python -m playwright install chromium   (or uses installed Chrome)
Privacy: record with a demo/test account where possible. Never commit the browser profile.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import die, need  # noqa: E402

DEFAULT_PROFILE = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / "zoteva-video-studio" / "browser-profile"

CURSOR_JS = r"""
(() => {
  if (window.__zvCursor) return; window.__zvCursor = true;
  const add = () => {
    const c = document.createElement('div');
    c.id = '__zv_cursor';
    c.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;z-index:2147483647;pointer-events:none;' +
      'transform:translate(-3px,-2px);transition:transform 60ms';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M4 2.5l15 9.2-6.6 1.4 3.9 7.1-2.6 1.4-3.9-7.1L4 19.3z" fill="#fff" stroke="#111" stroke-width="1.3" stroke-linejoin="round"/></svg>';
    document.documentElement.appendChild(c);
    addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => { c.style.transform = 'translate(-3px,-2px) scale(0.85)'; }, true);
    addEventListener('mouseup', () => { c.style.transform = 'translate(-3px,-2px) scale(1)'; }, true);
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', add); else add();
})();
"""

REDACT_JS = r"""
(cfg) => {
  const apply = () => {
    for (const sel of cfg.blur || []) document.querySelectorAll(sel).forEach(el => { el.style.filter = 'blur(9px)'; });
    if (!(cfg.redact_text || []).length) return;
    const re = new RegExp('(' + cfg.redact_text.map(s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'g');
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const hits = [];
    while (walker.nextNode()) { const n = walker.currentNode; if (re.test(n.nodeValue) && !n.parentElement.closest('[data-zv-redacted]')) hits.push(n); re.lastIndex = 0; }
    for (const n of hits) {
      const span = document.createElement('span'); span.setAttribute('data-zv-redacted', '1');
      span.innerHTML = n.nodeValue.replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])).replace(re, '<span style="filter:blur(7px)">$1</span>');
      n.parentNode.replaceChild(span, n);
    }
  };
  apply();
  if (!window.__zvObs) { window.__zvObs = new MutationObserver(() => apply()); window.__zvObs.observe(document.body, {subtree: true, childList: true, characterData: true}); }
}
"""


def launch(p, profile: Path, headless: bool, w: int, h: int):
    profile.mkdir(parents=True, exist_ok=True)
    kw = dict(user_data_dir=str(profile), headless=headless, viewport={"width": w, "height": h},
              device_scale_factor=1, args=[f"--window-size={w},{h + 120}"])
    chrome = os.environ.get("CAPTURE_CHROME")
    try:
        if chrome:
            return p.chromium.launch_persistent_context(executable_path=chrome, **kw)
        return p.chromium.launch_persistent_context(channel="chrome", **kw)  # installed Google Chrome
    except Exception:
        return p.chromium.launch_persistent_context(**kw)  # Playwright's bundled Chromium


# NOTE: never use time.sleep() while recording — Playwright's sync API only dispatches CDP events
# (screencast frames + acks) during Playwright calls, so plain sleeps stall the capture.
def smooth_move(page, x, y, duration=0.6):
    page.mouse.move(x, y, steps=max(8, int(duration * 40)))


def run_steps(page, flow, marks, t0):
    for st in flow.get("steps", []):
        if "goto" in st:
            page.goto(st["goto"], wait_until="networkidle")
        elif "wait" in st:
            page.wait_for_timeout(float(st["wait"]) * 1000)
        elif "click" in st:
            loc = page.locator(st["click"]).first
            loc.wait_for(timeout=30000)
            b = loc.bounding_box()
            smooth_move(page, b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, st.get("move", 0.7))
            page.wait_for_timeout(150)
            page.mouse.down(); page.wait_for_timeout(80); page.mouse.up()
        elif "type" in st:
            spec = st["type"]
            loc = page.locator(spec["selector"]).first
            loc.wait_for(timeout=30000)
            b = loc.bounding_box()
            smooth_move(page, b["x"] + min(60, b["width"] / 2), b["y"] + b["height"] / 2)
            loc.click()
            loc.press_sequentially(spec["text"], delay=1000.0 / float(spec.get("cps", 14)))
        elif "press" in st:
            page.keyboard.press(st["press"])
        elif "wait_for" in st:
            if st.get("mark") and st["wait_for"].startswith("text="):
                # the PAGE flips the marker in the same paint the text appears -> frame-exact mark
                page.evaluate("""([needle, n]) => {
                  const flip = () => { let m = document.getElementById('__zv_mark');
                    if (!m) { m = document.createElement('div'); m.id='__zv_mark';
                      m.style.cssText='position:fixed;right:0;bottom:0;width:4px;height:4px;z-index:2147483647;pointer-events:none';
                      document.documentElement.appendChild(m); }
                    m.style.background = n % 2 ? 'rgb(255,0,255)' : 'rgb(0,255,0)'; };
                  if (document.body.innerText.includes(needle)) { flip(); return; }
                  const ob = new MutationObserver(() => { if (document.body.innerText.includes(needle)) { ob.disconnect(); flip(); } });
                  ob.observe(document.body, {subtree: true, childList: true, characterData: true}); }""", [st["wait_for"][5:], len(marks)])
                marks[st["mark"]] = page.evaluate("Date.now() / 1000")  # provisional; replaced by measured time
            page.locator(st["wait_for"]).first.wait_for(timeout=float(st.get("timeout", 60)) * 1000)
        elif "scroll" in st:
            dist, dur = float(st["scroll"]), float(st.get("duration", 1.5))
            n = max(1, int(dur * 30))
            for _ in range(n):
                page.mouse.wheel(0, dist / n); page.wait_for_timeout(dur / n * 1000)
        elif "hover" in st:
            b = page.locator(st["hover"]).first.bounding_box()
            smooth_move(page, b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, st.get("move", 0.7))
        elif "mark" in st:
            # Flip a 4px corner marker; the exact video time is measured from the frames afterwards.
            page.evaluate("""(n) => { let m = document.getElementById('__zv_mark');
              if (!m) { m = document.createElement('div'); m.id='__zv_mark';
                m.style.cssText='position:fixed;right:0;bottom:0;width:4px;height:4px;z-index:2147483647;pointer-events:none';
                document.documentElement.appendChild(m); }
              m.style.background = n % 2 ? 'rgb(255,0,255)' : 'rgb(0,255,0)'; }""", len(marks))
            marks[st["mark"]] = page.evaluate("Date.now() / 1000")
        else:
            print(f"unknown step {st}", file=sys.stderr)


def frames_to_mp4(frames, out: Path, fps=30, tail=0.5):
    need("ffmpeg")
    with tempfile.TemporaryDirectory() as d:
        lst = Path(d) / "list.txt"
        lines = []
        for i, (ts, data) in enumerate(frames):
            fp = Path(d) / f"f{i:06d}.jpg"
            fp.write_bytes(data)
            nxt = frames[i + 1][0] if i + 1 < len(frames) else ts + tail
            lines.append(f"file '{fp.as_posix()}'\nduration {max(nxt - ts, 1.0 / fps):.4f}")
        lines.append(f"file '{(Path(d) / f'f{len(frames) - 1:06d}.jpg').as_posix()}'")
        lst.write_text("\n".join(lines))
        tmp = out.with_suffix(".partial.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-vf", f"fps={fps},scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p", "-c:v", "libx264",
                        "-crf", "14", "-preset", "slow", "-movflags", "+faststart", str(tmp)], check=True)
        os.replace(tmp, out)


def measure_marks(video: Path, names: list[str], fallback: dict) -> dict:
    """Find when the corner marker changes colour (green/magenta alternating) in the encoded video."""
    import numpy as np
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip().split(","))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"crop=2:2:{w - 3}:{h - 3}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    px = np.frombuffer(raw, np.uint8).reshape(-1, 4, 3).mean(axis=1)
    state = [("g" if (g > 150 and r < 120 and b < 120) else "m" if (r > 150 and b > 150 and g < 120) else None) for r, g, b in px]
    out, k, prev = {}, 0, None
    for i, sname in enumerate(state):
        want = "g" if k % 2 == 0 else "m"
        if k < len(names) and sname == want and prev != want:
            out[names[k]] = round(i / 30.0, 3); k += 1
        prev = sname
    for n in names:  # anything not detected falls back to clock-based time
        out.setdefault(n, fallback[n])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("login"); l.add_argument("--url", default="https://app.hellowokil.com"); l.add_argument("--profile", default=str(DEFAULT_PROFILE))
    r = sub.add_parser("record")
    r.add_argument("--flow", required=True); r.add_argument("--out", required=True)
    r.add_argument("--profile", default=str(DEFAULT_PROFILE)); r.add_argument("--width", type=int, default=1600)
    r.add_argument("--height", type=int, default=900); r.add_argument("--headless", action="store_true")
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        die("pip install playwright  (then: python -m playwright install chromium, unless Google Chrome is installed)")
    with sync_playwright() as p:
        if a.cmd == "login":
            ctx = launch(p, Path(a.profile), False, 1400, 860)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(a.url)
            print("Sign in in the browser window that opened. Close that window when you see the app home screen.")
            try:
                page.wait_for_event("close", timeout=0)
            except Exception:
                pass
            ctx.close()
            print(f"Session saved in {a.profile} (stays on this computer).")
            return
        flow = json.loads(Path(a.flow).read_text(encoding="utf-8-sig"))
        ctx = launch(p, Path(a.profile), a.headless, a.width, a.height)
        ctx.add_init_script(CURSOR_JS)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(flow["url"], wait_until="networkidle")
        cfg = {"blur": flow.get("blur", []), "redact_text": flow.get("redact_text", [])}
        page.evaluate(REDACT_JS, cfg)
        page.on("framenavigated", lambda fr: fr == page.main_frame and page.evaluate(REDACT_JS, cfg))
        if flow.get("pre_steps"):  # e.g. open Niti AI before recording so private dashboards never get filmed
            run_steps(page, {"steps": flow["pre_steps"]}, {}, time.monotonic())
            page.evaluate(REDACT_JS, cfg)
            page.wait_for_timeout(1000)
        page.mouse.move(a.width * 0.6, a.height * 0.6)
        cdp = ctx.new_cdp_session(page)
        frames = []

        def on_frame(ev):
            frames.append((ev["metadata"]["timestamp"], base64.b64decode(ev["data"])))
            try:
                cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception:
                pass

        cdp.on("Page.screencastFrame", on_frame)
        page.wait_for_timeout(600)
        t_epoch = page.evaluate("Date.now() / 1000")  # browser clock = screencast clock
        t0 = time.monotonic()
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": a.width, "maxHeight": a.height, "everyNthFrame": 1})
        marks = {}
        try:
            run_steps(page, flow, marks, t0)
            page.wait_for_timeout(800)
        finally:
            cdp.send("Page.stopScreencast")
            page.wait_for_timeout(300)
            ctx.close()
    if not frames:
        die("No frames captured.")
    frames = [(max(0.0, ts - t_epoch), data) for ts, data in frames]
    marks = {k: round(v - t_epoch, 3) for k, v in marks.items()}
    if frames[0][0] > 0:  # hold the first painted frame from t=0 so video time == flow time (marks stay exact)
        frames.insert(0, (0.0, frames[0][1]))
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    frames_to_mp4(frames, out)
    marks = measure_marks(out, list(marks.keys()), marks)
    # marks are wall-clock from flow start; screencast starts ~at t0, so they map directly onto the video
    Path(str(out.with_suffix("")) + ".marks.json").write_text(json.dumps(marks, indent=2))
    print(f"capture -> {out}  ({frames[-1][0]:.1f}s, {len(frames)} painted frames)  marks: {marks}")


if __name__ == "__main__":
    main()
