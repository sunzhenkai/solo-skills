#!/usr/bin/env python3
"""
Runtime + screenshot acceptance check for a rendered Flow Atlas HTML file.

Engines (auto-detected in order):
  1. playwright  — Python `playwright` package + an installed Chromium (full checks)
  2. chrome      — a Chrome/Chromium binary on PATH (DOM + console + screenshot; no HUD geometry)
If neither is available the result is "unverified" (exit 2) — never reported as passed.

Checks:
  - no uncaught page errors / console errors
  - concept counter (#cnt-all) rendered with a non-zero value
  - top HUD bars (.hud-title / .hud-index / .hud-tools) do not overlap at the given viewport
  - screenshot saved for visual review

Usage:
  python3 verify_html.py <output.html> [--screenshot PATH] [--width 1920] [--height 1080]
                         [--engine auto|playwright|chrome] [--chrome-arg ARG ...]

Exit codes: 0 passed, 1 failed, 2 unverified (no usable headless browser).
Prints a JSON report on stdout.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HUD_SELECTORS = (".hud-title", ".hud-index", ".hud-tools")
CHROME_BINARIES = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "chrome")


def rects_overlap(a, b):
    return not (a["right"] <= b["x"] or b["right"] <= a["x"] or a["bottom"] <= b["y"] or b["bottom"] <= a["y"])


def hud_overlaps(rects):
    visible = [r for r in rects if r and r["width"] > 0 and r["height"] > 0]
    out = []
    for i in range(len(visible)):
        for j in range(i + 1, len(visible)):
            if rects_overlap(visible[i], visible[j]):
                out.append(f"{visible[i]['sel']} overlaps {visible[j]['sel']}")
    return out


def run_playwright(html: Path, shot: Path, width: int, height: int):
    try:
        from playwright.sync_api import sync_playwright  # optional runtime dependency
    except ImportError:
        return None, "python package 'playwright' not installed"

    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
            page.goto(html.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(600)
            cnt = page.evaluate("() => { const el = document.getElementById('cnt-all'); return el ? el.textContent.trim() : null; }")
            rects = page.evaluate(
                """(sels) => sels.map(s => {
                    const el = document.querySelector(s);
                    if (!el) return null;
                    const r = el.getBoundingClientRect();
                    const cs = getComputedStyle(el);
                    if (cs.display === 'none' || cs.visibility === 'hidden') return null;
                    return {sel: s, x: r.x, y: r.y, right: r.right, bottom: r.bottom, width: r.width, height: r.height};
                })""",
                list(HUD_SELECTORS),
            )
            page.screenshot(path=str(shot))
            browser.close()
    except Exception as ex:  # browser binary missing or launch failure
        return None, f"playwright launch failed: {ex.__class__.__name__}: {str(ex).splitlines()[0] if str(ex) else ''}"

    return {"engine": "playwright", "errors": errors, "concept_count": cnt, "hud_overlaps": hud_overlaps(rects), "hud_checked": True}, None


def find_chrome():
    for name in CHROME_BINARIES:
        path = shutil.which(name)
        if path:
            return path
    return None


def run_chrome(html: Path, shot: Path, width: int, height: int, extra_args):
    binary = find_chrome()
    if not binary:
        return None, f"no Chrome/Chromium binary on PATH (tried: {', '.join(CHROME_BINARIES)})"
    uri = html.resolve().as_uri()
    base = [binary, "--headless=new", "--disable-gpu", *extra_args]
    try:
        dom = subprocess.run(
            [*base, "--enable-logging=stderr", "--v=0", "--virtual-time-budget=5000", "--dump-dom", uri],
            capture_output=True, text=True, timeout=60,
        )
        subprocess.run(
            [*base, f"--window-size={width},{height}", "--virtual-time-budget=4000", f"--screenshot={shot}", uri],
            capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.SubprocessError) as ex:
        return None, f"chrome run failed: {ex}"
    if dom.returncode != 0 and not dom.stdout.strip():
        return None, f"chrome exited {dom.returncode}: {dom.stderr.strip().splitlines()[-1] if dom.stderr.strip() else 'no output'}"

    errors = [
        ln.strip()
        for ln in dom.stderr.splitlines()
        if "Uncaught" in ln
        or (":CONSOLE(" in ln and re.search(r"\b(?:error|exception|failed|syntaxerror|typeerror|referenceerror)\b", ln, re.I))
    ]
    m = re.search(r'id="cnt-all"[^>]*>\s*([^<]*)<', dom.stdout)
    cnt = m.group(1).strip() if m else None
    return {"engine": "chrome", "errors": errors, "concept_count": cnt, "hud_overlaps": [], "hud_checked": False}, None


def main() -> int:
    ap = argparse.ArgumentParser(description="Runtime + screenshot acceptance check for a Flow Atlas HTML file")
    ap.add_argument("html", type=Path)
    ap.add_argument("--screenshot", type=Path, default=None, help="PNG output path (default: <html>.preview.png)")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--engine", choices=("auto", "playwright", "chrome"), default="auto")
    ap.add_argument("--chrome-arg", action="append", default=[], help="Extra flag passed to the Chrome binary (repeatable)")
    args = ap.parse_args()

    if not args.html.is_file():
        print(json.dumps({"status": "failed", "reasons": [f"file not found: {args.html}"]}, ensure_ascii=False))
        return 1
    shot = args.screenshot or args.html.with_suffix(".preview.png")
    shot.parent.mkdir(parents=True, exist_ok=True)

    tried = []
    result = None
    engines = ("playwright", "chrome") if args.engine == "auto" else (args.engine,)
    for engine in engines:
        if engine == "playwright":
            result, why = run_playwright(args.html, shot, args.width, args.height)
        else:
            result, why = run_chrome(args.html, shot, args.width, args.height, args.chrome_arg)
        if result:
            break
        tried.append(f"{engine}: {why}")

    if not result:
        print(json.dumps({
            "status": "unverified",
            "reasons": tried,
            "hint": "install a headless browser (pip install playwright && playwright install chromium, or Chrome/Chromium) and rerun",
        }, ensure_ascii=False, indent=2))
        return 2

    reasons = list(result["errors"])
    cnt = result["concept_count"]
    if cnt is None:
        reasons.append("#cnt-all not found in rendered DOM")
    elif not re.fullmatch(r"\d+", cnt) or int(cnt) == 0:
        reasons.append(f"#cnt-all rendered as {cnt!r} (expected a non-zero count)")
    reasons.extend(result["hud_overlaps"])
    if not shot.is_file() or shot.stat().st_size == 0:
        reasons.append(f"screenshot not produced: {shot}")

    report = {
        "status": "passed" if not reasons else "failed",
        "engine": result["engine"],
        "concept_count": cnt,
        "hud_checked": result["hud_checked"],
        "screenshot": str(shot.resolve()),
        "reasons": reasons,
        "next": "open the screenshot with an image viewer and confirm the main flow reads left-to-right without label collisions",
    }
    if tried:
        report["fallback_from"] = tried
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    sys.exit(main())
