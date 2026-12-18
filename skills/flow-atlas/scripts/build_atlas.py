#!/usr/bin/env python3
"""
Unified Flow Atlas build pipeline:
  [auto-layout] -> validate -> render -> [verify] -> [export-md] -> [open]

Runs in-process using Python 3 standard library modules (plus optional Playwright/Chrome
for runtime verification) and emits a single structured JSON summary on stdout.

Exit codes:
  0  all requested stages passed
  1  invalid JSON, validation error, render error, or runtime verification failure
  2  HTML rendered cleanly, but runtime verification could not run (no headless browser)

Usage:
  python3 build_atlas.py <spec.json> <output.html>
                         [--auto-layout] [--force-layout] [--write-layout PATH]
                         [--plain] [--verify | --skip-verify]
                         [--screenshot PATH] [--width 1920] [--height 1080]
                         [--engine auto|playwright|chrome] [--chrome-bin PATH]
                         [--no-default-paths] [--chrome-arg ARG ...]
                         [--export-md DIR] [--prefix SLUG] [--link-style md|wiki]
                         [--open]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from export_md import export_bundle  # noqa: E402
from render_flow import render_spec  # noqa: E402
from validate_flow import validate_spec  # noqa: E402
from verify_html import verify_html  # noqa: E402


def _open_in_browser(path: Path) -> dict:
    resolved = str(path.resolve())
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", resolved], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif sys.platform == "win32":
            os.startfile(resolved)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", resolved], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"status": "opened", "path": resolved}
    except Exception as ex:
        return {"status": "skipped", "reason": str(ex)}


def run_pipeline(
    spec_path: Path,
    out_html: Path,
    *,
    auto_layout: bool = False,
    force_layout: bool = False,
    write_layout: Path | None = None,
    plain: bool = False,
    verify: bool = True,
    screenshot: Path | None = None,
    width: int = 1920,
    height: int = 1080,
    engine: str = "auto",
    chrome_bin: str | None = None,
    allow_default_paths: bool = True,
    chrome_args: list[str] | None = None,
    export_md_dir: Path | None = None,
    prefix: str | None = None,
    link_style: str = "md",
    open_browser: bool = False,
    allow_concept_config_ref: bool = False,
    check_modals: bool = False,
) -> tuple[dict, int]:
    t_total = time.monotonic()
    timing_ms: dict[str, int] = {}
    report: dict = {
        "status": "failed",
        "spec": str(spec_path.resolve()) if spec_path.exists() else str(spec_path),
        "output": str(out_html.resolve()),
        "timing_ms": timing_ms,
    }

    if not spec_path.is_file():
        report["error"] = f"spec file not found: {spec_path}"
        return report, 1

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as ex:
        report["error"] = f"invalid JSON: {ex}"
        return report, 1

    # 1. Optional deterministic auto-layout
    if auto_layout or force_layout or write_layout is not None:
        t0 = time.monotonic()
        from layout_flow import layout_spec
        spec = layout_spec(spec, force=force_layout)
        timing_ms["layout"] = int((time.monotonic() - t0) * 1000)
        layout_info: dict = {"applied": True, "force": force_layout}
        if write_layout is not None:
            write_layout.parent.mkdir(parents=True, exist_ok=True)
            write_layout.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            layout_info["written_to"] = str(write_layout.resolve())
        report["layout"] = layout_info

    # 2. Validate
    t0 = time.monotonic()
    val = validate_spec(spec, allow_concept_config_ref=allow_concept_config_ref)
    timing_ms["validate"] = int((time.monotonic() - t0) * 1000)
    report["validation"] = {
        "valid": val["valid"],
        "mode": val["mode"],
        "error_count": len(val["errors"]),
        "warning_count": len(val["warnings"]),
        "errors": val["errors"],
        "warnings": val["warnings"],
        "counts": val["counts"],
    }
    if not val["valid"]:
        report["status"] = "validation_failed"
        timing_ms["total"] = int((time.monotonic() - t_total) * 1000)
        return report, 1

    # 3. Render standalone HTML
    t0 = time.monotonic()
    render_info = render_spec(spec, out_html, plain=plain, quiet=True)
    timing_ms["render"] = int((time.monotonic() - t0) * 1000)
    report["render"] = render_info

    # 4. Optional Markdown export (consumes the laid-out spec if written, else source spec)
    if export_md_dir is not None:
        t0 = time.monotonic()
        src_for_md = write_layout if (write_layout is not None and write_layout.is_file()) else spec_path
        md_stats = export_bundle(src_for_md, export_md_dir, prefix=prefix, link_style=link_style, quiet=True)
        timing_ms["export_md"] = int((time.monotonic() - t0) * 1000)
        report["export_md"] = {
            "output_dir": str(export_md_dir.resolve()),
            "index": str((export_md_dir / "INDEX.md").resolve()),
            "link_style": link_style,
            **md_stats,
        }

    # 5. Optional runtime + screenshot verification
    exit_code = 0
    if verify:
        t0 = time.monotonic()
        v_report, v_code = verify_html(
            out_html,
            screenshot=screenshot,
            width=width,
            height=height,
            engine=engine,
            chrome_bin=chrome_bin,
            allow_default_paths=allow_default_paths,
            chrome_args=chrome_args,
            check_modals=check_modals,
        )
        timing_ms["verify"] = int((time.monotonic() - t0) * 1000)
        report["verify"] = v_report
        if v_code == 0:
            report["status"] = "passed"
            exit_code = 0
        elif v_code == 2:
            report["status"] = "rendered_unverified"
            exit_code = 2
        else:
            report["status"] = "verify_failed"
            exit_code = 1
    else:
        report["status"] = "rendered"
        exit_code = 0

    if open_browser and exit_code in (0, 2):
        report["open"] = _open_in_browser(out_html)

    timing_ms["total"] = int((time.monotonic() - t_total) * 1000)
    return report, exit_code


def main() -> int:
    ap = argparse.ArgumentParser(description="Unified Flow Atlas build pipeline (layout -> validate -> render -> verify)")
    ap.add_argument("spec", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--auto-layout", action="store_true", help="Auto-compute geometry for unpositioned lanes/nodes/edges")
    ap.add_argument("--force-layout", action="store_true", help="Recompute geometry for all lanes/nodes/edges")
    ap.add_argument("--write-layout", type=Path, default=None, help="Persist laid-out flow-spec.json to PATH")
    ap.add_argument("--plain", action="store_true", help="Embed uncompressed JSON payload instead of gzip+base64")
    ap.add_argument("--verify", dest="verify", action="store_true", default=True, help="Run headless browser check (default)")
    ap.add_argument("--skip-verify", dest="verify", action="store_false", help="Skip headless browser verification")
    ap.add_argument("--screenshot", type=Path, default=None, help="PNG output path (default: <output>.preview.png)")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--engine", choices=("auto", "playwright", "chrome"), default="auto")
    ap.add_argument("--chrome-bin", default=None, help="Explicit Chrome/Chromium/Edge binary path")
    ap.add_argument("--no-default-paths", action="store_true", help="Disable OS standard Chrome path lookup")
    ap.add_argument("--chrome-arg", action="append", default=[], help="Extra flag passed to Chrome (repeatable)")
    ap.add_argument("--export-md", type=Path, default=None, help="Also export Markdown bundle into DIR")
    ap.add_argument("--prefix", default=None, help="Markdown synthesis filename prefix")
    ap.add_argument("--link-style", choices=("md", "wiki"), default="md")
    ap.add_argument("--open", dest="open_browser", action="store_true", help="Open generated HTML in system browser")
    ap.add_argument(
        "--allow-concept-config-ref",
        action="store_true",
        help="Allow flow[].uses[kind=config].ref to reference a concept id instead of a top-level configs{} key",
    )
    ap.add_argument(
        "--check-modals",
        action="store_true",
        help="Also open 1 mainline node modal and the 1st logicExplainers tab during browser verification",
    )
    args = ap.parse_args()

    report, code = run_pipeline(
        args.spec,
        args.output,
        auto_layout=args.auto_layout,
        force_layout=args.force_layout,
        write_layout=args.write_layout,
        plain=args.plain,
        verify=args.verify,
        screenshot=args.screenshot,
        width=args.width,
        height=args.height,
        engine=args.engine,
        chrome_bin=args.chrome_bin,
        allow_default_paths=not args.no_default_paths,
        chrome_args=args.chrome_arg,
        export_md_dir=args.export_md,
        prefix=args.prefix,
        link_style=args.link_style,
        open_browser=args.open_browser,
        allow_concept_config_ref=args.allow_concept_config_ref,
        check_modals=args.check_modals,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
