#!/usr/bin/env python3
"""
Runtime + screenshot acceptance check for a rendered Flow Atlas HTML file.

Engines (auto-detected in order):
  1. playwright  — Python `playwright` package + an installed Chromium (full checks, single process)
  2. chrome      — Chrome/Chromium/Edge binary via --chrome-bin / FLOW_ATLAS_CHROME_BIN / PATH /
                   OS standard install paths (macOS .app / Windows Program Files / Linux).
                   Uses single-process pure-stdlib CDP for DOM + console + HUD geometry + screenshot,
                   falling back to CLI headless mode if local loopback sockets are restricted.
If neither is available the result is "unverified" (exit 2) — never reported as passed.

Usage:
  python3 verify_html.py <output.html> [--screenshot PATH] [--width 1920] [--height 1080]
                         [--engine auto|playwright|chrome] [--chrome-bin PATH]
                         [--no-default-paths] [--chrome-arg ARG ...]

Exit codes: 0 passed, 1 failed, 2 unverified (no usable headless browser).
Prints a JSON report on stdout.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

HUD_SELECTORS = (".hud-title", ".hud-index", ".hud-tools")
CHROME_BINARIES = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "chrome")

_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
_HUD_EVAL_JS = """(() => {
  const el = document.getElementById('cnt-all');
  const cnt = el ? el.textContent.trim() : null;
  const sels = %s;
  const rects = sels.map(s => {
    const node = document.querySelector(s);
    if (!node) return null;
    const r = node.getBoundingClientRect();
    const cs = getComputedStyle(node);
    if (cs.display === 'none' || cs.visibility === 'hidden') return null;
    return {sel: s, x: r.x, y: r.y, right: r.right, bottom: r.bottom, width: r.width, height: r.height};
  });
  return {cnt, rects};
})()""" % json.dumps(list(HUD_SELECTORS))

_MODAL_CHECK_JS = """(() => {
  const out = { checked: true, node_id: null, node_modal_ok: false, logic_modal_ok: null, overflows: [] };
  const checkOverflow = (scopeLabel, root) => {
    if (!root) return;
    const rootRect = root.getBoundingClientRect();
    if (rootRect.width <= 0) return;
    const rootCs = getComputedStyle(root);
    if (root.scrollWidth > root.clientWidth + 4 && rootCs.overflowX !== 'auto' && rootCs.overflowX !== 'scroll') {
      out.overflows.push(`${scopeLabel} scrollWidth(${root.scrollWidth}) > clientWidth(${root.clientWidth})`);
    }
    const items = root.querySelectorAll('.fstep, .use-chip, .sec-val, .plain-box, .l-tldr, .l-step');
    for (const el of items) {
      const r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) continue;
      if (r.right > rootRect.right + 4) {
        const cls = (el.className || el.tagName || '').toString().trim().split(/\\s+/)[0];
        out.overflows.push(`${scopeLabel} .${cls} extends ${Math.round(r.right - rootRect.right)}px past container`);
        if (out.overflows.length >= 6) break;
      }
    }
  };
  const nodeEl = document.querySelector('.node.is-mainline[data-id]') || document.querySelector('.node[data-id]');
  if (nodeEl && typeof window.navigateToNodeStep === 'function') {
    const nid = nodeEl.dataset.id;
    out.node_id = nid;
    window.navigateToNodeStep(nid);
    const backdrop = document.getElementById('modal-backdrop');
    const modal = document.getElementById('detail-modal');
    const body = modal ? modal.querySelector('.modal-body') : null;
    out.node_modal_ok = !!(backdrop && backdrop.classList.contains('open') && modal && modal.getBoundingClientRect().width > 0);
    if (out.node_modal_ok) checkOverflow(`node-modal(${nid})`, body || modal);
    const closeBtn = document.getElementById('btn-close-modal');
    if (closeBtn) closeBtn.click();
  }
  const btnLogic = document.getElementById('btn-open-logic');
  if (btnLogic && typeof window.openLogicModal === 'function') {
    window.openLogicModal();
    const lb = document.getElementById('logic-backdrop');
    const activePanel = lb ? lb.querySelector('.lpanel.active') : null;
    out.logic_modal_ok = !!(lb && lb.classList.contains('open') && activePanel && activePanel.textContent.trim().length > 0);
    if (out.logic_modal_ok) checkOverflow('logic-modal(tab0)', activePanel);
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
  }
  return out;
})()"""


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


def default_chrome_paths(platform_name: str | None = None, env: dict | None = None) -> list[str]:
    """Return OS-standard Chrome/Chromium/Edge binary paths without resolving app-bundle symlinks."""
    plat = platform_name or sys.platform
    env_map = env if env is not None else os.environ
    home = Path(env_map.get("HOME", str(Path.home())))
    if plat == "darwin":
        return [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            str(home / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            str(home / "Applications/Chromium.app/Contents/MacOS/Chromium"),
            str(home / "Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ]
    if plat == "win32":
        roots = [
            env_map.get("PROGRAMFILES", r"C:\Program Files"),
            env_map.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
            env_map.get("LOCALAPPDATA", ""),
        ]
        rels = (
            r"Google\Chrome\Application\chrome.exe",
            r"Chromium\Application\chrome.exe",
            r"Microsoft\Edge\Application\msedge.exe",
        )
        out = []
        for root in roots:
            if not root:
                continue
            for rel in rels:
                out.append(str(Path(root) / rel))
        return out
    return [
        "/usr/bin/google-chrome-stable",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/snap/bin/chromium",
    ]


def find_chrome(
    explicit_bin: str | None = None,
    allow_default_paths: bool = True,
    platform_name: str | None = None,
    env: dict | None = None,
) -> str | None:
    env_map = env if env is not None else os.environ
    override = explicit_bin or env_map.get("FLOW_ATLAS_CHROME_BIN")
    if override and os.path.isfile(override):
        return override

    path_env = env_map.get("PATH")
    for name in CHROME_BINARIES:
        found = shutil.which(name, path=path_env)
        if found:
            return found

    if allow_default_paths and str(env_map.get("FLOW_ATLAS_NO_DEFAULT_CHROME_PATHS", "")).lower() not in ("1", "true", "yes"):
        for candidate in default_chrome_paths(platform_name=platform_name, env=env_map):
            if os.path.isfile(candidate):
                return candidate
    return None


def run_playwright(html: Path, shot: Path, width: int, height: int, check_modals: bool = False):
    try:
        from playwright.sync_api import sync_playwright  # optional runtime dependency
    except ImportError:
        return None, "python package 'playwright' not installed"

    errors = []
    modal_check = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
            page.goto(html.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(600)
            payload = page.evaluate(_HUD_EVAL_JS)
            page.screenshot(path=str(shot))
            if check_modals:
                modal_check = page.evaluate(_MODAL_CHECK_JS)
                page.wait_for_timeout(150)
            browser.close()
    except Exception as ex:  # browser binary missing or launch failure
        return None, f"playwright launch failed: {ex.__class__.__name__}: {str(ex).splitlines()[0] if str(ex) else ''}"

    cnt = payload.get("cnt") if isinstance(payload, dict) else None
    rects = payload.get("rects") if isinstance(payload, dict) else []
    return {
        "engine": "playwright",
        "errors": errors,
        "concept_count": cnt,
        "hud_overlaps": hud_overlaps(rects),
        "hud_checked": True,
        "modal_check": modal_check,
    }, None


class _SimpleWS:
    """Minimal pure-stdlib RFC6455 client for local Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 15.0):
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("WebSocket handshake closed unexpectedly")
            buf += chunk
        header, rest = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in header.splitlines()[0]:
            raise ConnectionError(f"WebSocket upgrade rejected: {header.splitlines()[0]!r}")
        expected = base64.b64encode(hashlib.sha1((key + _WS_GUID).encode("ascii")).digest()).decode("ascii")
        if expected.encode("ascii") not in header:
            raise ConnectionError("WebSocket accept key mismatch")
        self._buf = bytearray(rest)

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("WebSocket connection closed")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        length = len(payload)
        hdr = bytearray([0x81])
        if length < 126:
            hdr.append(0x80 | length)
        elif length < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", length))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", length))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def recv_text(self, timeout: float | None = None) -> str:
        if timeout is not None:
            self.sock.settimeout(timeout)
        fragments = []
        while True:
            b0, b1 = self._read_exact(2)
            fin = bool(b0 & 0x80)
            opcode = b0 & 0x0F
            masked = bool(b1 & 0x80)
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else None
            data = self._read_exact(length)
            if mask:
                data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
            if opcode == 0x8:
                raise ConnectionError("WebSocket closed by peer")
            if opcode == 0x9:  # ping -> pong
                self.sock.sendall(bytes([0x8A, 0x80]) + os.urandom(4))
                continue
            if opcode == 0xA:
                continue
            fragments.append(data)
            if fin:
                return b"".join(fragments).decode("utf-8", errors="replace")

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def _run_chrome_cdp(
    binary: str,
    html: Path,
    shot: Path,
    width: int,
    height: int,
    extra_args: list[str],
    check_modals: bool = False,
):
    """Run headless Chrome once via CDP to collect console errors, DOM/HUD geometry, and screenshot."""
    uri = html.resolve().as_uri()
    tmpdir = tempfile.mkdtemp(prefix="flow-atlas-cdp-")
    try:
        cmd = [
            binary,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--remote-debugging-port=0",
            f"--user-data-dir={tmpdir}",
            f"--window-size={width},{height}",
            *extra_args,
            "about:blank",
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        ws = None
        try:
            port = None
            deadline = time.monotonic() + 10.0
            stderr_lines = []
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                line = proc.stderr.readline() if proc.stderr else ""
                if not line:
                    time.sleep(0.05)
                    continue
                stderr_lines.append(line.strip())
                m = re.search(r"DevTools listening on ws://[^:]+:(\d+)/", line)
                if m:
                    port = int(m.group(1))
                    break
            if not port:
                tail = stderr_lines[-1] if stderr_lines else "no DevTools port reported"
                return None, f"chrome CDP startup failed: {tail}"

            page_ws_url = None
            list_deadline = time.monotonic() + 5.0
            while time.monotonic() < list_deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as resp:
                        targets = json.loads(resp.read().decode("utf-8"))
                    for t in targets:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            page_ws_url = t["webSocketDebuggerUrl"]
                            break
                    if page_ws_url:
                        break
                except Exception:
                    time.sleep(0.1)
            if not page_ws_url:
                return None, "chrome CDP page target not found"

            ws = _SimpleWS(page_ws_url, timeout=15.0)
            msg_id = 0
            errors = []
            load_fired = False

            def _handle_event(msg):
                nonlocal load_fired
                method = msg.get("method")
                params = msg.get("params") or {}
                if method == "Page.loadEventFired":
                    load_fired = True
                elif method == "Runtime.exceptionThrown":
                    details = params.get("exceptionDetails") or {}
                    exc = details.get("exception") or {}
                    desc = exc.get("description") or details.get("text") or "uncaught exception"
                    errors.append(f"pageerror: {desc.splitlines()[0]}")
                elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
                    parts = [
                        str(a.get("value") if "value" in a else a.get("description", ""))
                        for a in params.get("args") or []
                    ]
                    errors.append(f"console.error: {' '.join(p for p in parts if p)}")

            def _call(method: str, params: dict | None = None):
                nonlocal msg_id
                msg_id += 1
                cid = msg_id
                ws.send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
                end = time.monotonic() + 15.0
                while time.monotonic() < end:
                    raw = ws.recv_text(timeout=max(0.2, end - time.monotonic()))
                    msg = json.loads(raw)
                    if msg.get("id") == cid:
                        if "error" in msg:
                            raise RuntimeError(f"CDP {method} error: {msg['error']}")
                        return msg.get("result") or {}
                    _handle_event(msg)
                raise TimeoutError(f"CDP {method} timed out")

            _call("Page.enable")
            _call("Runtime.enable")
            _call(
                "Emulation.setDeviceMetricsOverride",
                {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
            )
            _call("Page.navigate", {"url": uri})

            nav_deadline = time.monotonic() + 15.0
            while not load_fired and time.monotonic() < nav_deadline:
                try:
                    msg = json.loads(ws.recv_text(timeout=0.5))
                    _handle_event(msg)
                except socket.timeout:
                    continue

            # Allow async DecompressionStream('gzip') hydration to settle
            settle_end = time.monotonic() + 0.6
            while time.monotonic() < settle_end:
                try:
                    msg = json.loads(ws.recv_text(timeout=max(0.05, settle_end - time.monotonic())))
                    _handle_event(msg)
                except socket.timeout:
                    break

            eval_res = _call("Runtime.evaluate", {"expression": _HUD_EVAL_JS, "returnByValue": True})
            val = (eval_res.get("result") or {}).get("value") or {}
            cnt = val.get("cnt")
            rects = val.get("rects") or []

            shot_res = _call("Page.captureScreenshot", {"format": "png"})
            png_b64 = shot_res.get("data", "")
            if png_b64:
                shot.write_bytes(base64.b64decode(png_b64))

            modal_check = None
            if check_modals:
                m_res = _call("Runtime.evaluate", {"expression": _MODAL_CHECK_JS, "returnByValue": True})
                modal_check = (m_res.get("result") or {}).get("value")
                m_end = time.monotonic() + 0.15
                while time.monotonic() < m_end:
                    try:
                        msg = json.loads(ws.recv_text(timeout=max(0.03, m_end - time.monotonic())))
                        _handle_event(msg)
                    except socket.timeout:
                        break

            return {
                "engine": "chrome-cdp",
                "errors": errors,
                "concept_count": cnt,
                "hud_overlaps": hud_overlaps(rects),
                "hud_checked": True,
                "modal_check": modal_check,
            }, None
        except Exception as ex:
            return None, f"chrome CDP failed: {ex.__class__.__name__}: {ex}"
        finally:
            if ws:
                ws.close()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _run_chrome_cli(binary: str, html: Path, shot: Path, width: int, height: int, extra_args: list[str]):
    """Fallback CLI headless mode when CDP loopback is unavailable."""
    uri = html.resolve().as_uri()
    base = [binary, "--headless=new", "--disable-gpu", *extra_args]
    try:
        dom = subprocess.run(
            [*base, "--enable-logging=stderr", "--v=0", "--virtual-time-budget=2500", "--dump-dom", uri],
            capture_output=True, text=True, timeout=60,
        )
        subprocess.run(
            [*base, f"--window-size={width},{height}", "--virtual-time-budget=2500", f"--screenshot={shot}", uri],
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


def run_chrome(
    html: Path,
    shot: Path,
    width: int,
    height: int,
    extra_args: list[str],
    chrome_bin: str | None = None,
    allow_default_paths: bool = True,
    check_modals: bool = False,
):
    binary = find_chrome(explicit_bin=chrome_bin, allow_default_paths=allow_default_paths)
    if not binary:
        return None, f"no Chrome/Chromium binary found (checked PATH: {', '.join(CHROME_BINARIES)} and OS install paths)"
    res, cdp_err = _run_chrome_cdp(binary, html, shot, width, height, extra_args, check_modals=check_modals)
    if res:
        return res, None
    cli_res, cli_err = _run_chrome_cli(binary, html, shot, width, height, extra_args)
    if cli_res:
        cli_res["cdp_fallback_reason"] = cdp_err
        return cli_res, None
    return None, f"{cdp_err}; cli fallback: {cli_err}"


def verify_html(
    html: Path,
    screenshot: Path | None = None,
    width: int = 1920,
    height: int = 1080,
    engine: str = "auto",
    chrome_bin: str | None = None,
    allow_default_paths: bool = True,
    chrome_args: list[str] | None = None,
    check_modals: bool = False,
) -> tuple[dict, int]:
    """Run headless browser verification and return (report_dict, exit_code)."""
    if not html.is_file():
        return {"status": "failed", "reasons": [f"file not found: {html}"]}, 1
    shot = screenshot or html.with_suffix(".preview.png")
    shot.parent.mkdir(parents=True, exist_ok=True)
    extra_args = list(chrome_args or [])

    tried = []
    result = None
    engines = ("playwright", "chrome") if engine == "auto" else (engine,)
    for eng in engines:
        if eng == "playwright":
            result, why = run_playwright(html, shot, width, height, check_modals=check_modals)
        else:
            result, why = run_chrome(
                html, shot, width, height, extra_args,
                chrome_bin=chrome_bin, allow_default_paths=allow_default_paths,
                check_modals=check_modals,
            )
        if result:
            break
        tried.append(f"{eng}: {why}")

    if not result:
        return {
            "status": "unverified",
            "reasons": tried,
            "hint": "install a headless browser (pip install playwright && playwright install chromium, or Chrome/Chromium) and rerun",
        }, 2

    reasons = list(result["errors"])
    cnt = result["concept_count"]
    if cnt is None:
        reasons.append("#cnt-all not found in rendered DOM")
    elif not re.fullmatch(r"\d+", cnt) or int(cnt) == 0:
        reasons.append(f"#cnt-all rendered as {cnt!r} (expected a non-zero count)")
    reasons.extend(result["hud_overlaps"])
    modal_check = result.get("modal_check")
    if check_modals and isinstance(modal_check, dict):
        if modal_check.get("node_id") and not modal_check.get("node_modal_ok"):
            reasons.append(f"node modal failed to open for node '{modal_check.get('node_id')}'")
        if modal_check.get("logic_modal_ok") is False:
            reasons.append("logic explainer modal failed to open or first tab is empty")
        for ov in modal_check.get("overflows") or []:
            reasons.append(f"modal horizontal overflow: {ov}")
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
    if check_modals:
        report["modal_checked"] = isinstance(modal_check, dict)
        if isinstance(modal_check, dict):
            report["modal_check"] = modal_check
    if result.get("cdp_fallback_reason"):
        report["cdp_fallback_reason"] = result["cdp_fallback_reason"]
    if tried:
        report["fallback_from"] = tried
    return report, (0 if not reasons else 1)


def main() -> int:
    ap = argparse.ArgumentParser(description="Runtime + screenshot acceptance check for a Flow Atlas HTML file")
    ap.add_argument("html", type=Path)
    ap.add_argument("--screenshot", type=Path, default=None, help="PNG output path (default: <html>.preview.png)")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--engine", choices=("auto", "playwright", "chrome"), default="auto")
    ap.add_argument("--chrome-bin", default=None, help="Explicit Chrome/Chromium/Edge binary path")
    ap.add_argument("--no-default-paths", action="store_true", help="Do not scan OS standard Chrome installation directories")
    ap.add_argument("--chrome-arg", action="append", default=[], help="Extra flag passed to the Chrome binary (repeatable)")
    ap.add_argument("--check-modals", action="store_true", help="Also open 1 mainline node modal and the 1st logicExplainers tab to check JS errors and horizontal overflow")
    args = ap.parse_args()

    report, code = verify_html(
        args.html,
        screenshot=args.screenshot,
        width=args.width,
        height=args.height,
        engine=args.engine,
        chrome_bin=args.chrome_bin,
        allow_default_paths=not args.no_default_paths,
        chrome_args=args.chrome_arg,
        check_modals=args.check_modals,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
