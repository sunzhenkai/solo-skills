#!/usr/bin/env python3
"""纯标准库并发 unittest 运行器（无 pytest 时亦可快速跑完全仓 29 组测试）。

用法：
  python3 scripts/run_tests.py
  python3 scripts/run_tests.py --only taskrail,taskflow,tests
  python3 scripts/run_tests.py --jobs 6
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def discover_suites(only: set[str]) -> list[tuple[str, Path]]:
    all_suites: list[tuple[str, Path]] = [("tests", ROOT / "tests")]
    for p in sorted((ROOT / "skills").glob("*/tests")):
        if p.is_dir():
            all_suites.append((p.parent.name, p))
    if not only:
        return all_suites
    selected = [(name, path) for name, path in all_suites if name in only]
    missing = sorted(only - {name for name, _ in selected})
    if missing:
        raise SystemExit(f"未知测试集：{', '.join(missing)}")
    return selected


def run_one(name: str, suite_dir: Path) -> dict:
    started = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(suite_dir), "-p", "test_*.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - started
    out = (proc.stderr or "") + (proc.stdout or "")
    m_ran = re.search(r"Ran (\d+) tests?", out)
    m_skip = re.search(r"skipped=(\d+)", out)
    return {
        "name": name,
        "path": str(suite_dir.relative_to(ROOT)),
        "ok": proc.returncode == 0,
        "tests": int(m_ran.group(1)) if m_ran else 0,
        "skipped": int(m_skip.group(1)) if m_skip else 0,
        "seconds": elapsed,
        "output": out,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default="", help="逗号或空格分隔的测试集名（如 tests,taskrail,taskflow）")
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 4), help="并发 worker 数")
    args = parser.parse_args(argv)

    only = {tok for tok in re.split(r"[\s,]+", args.only.strip()) if tok}
    suites = discover_suites(only)
    started = time.monotonic()
    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(args.jobs, len(suites)))) as pool:
        future_map = {pool.submit(run_one, name, path): name for name, path in suites}
        for fut in as_completed(future_map):
            res = fut.result()
            results[res["name"]] = res

    ordered = [results[name] for name, _ in suites]
    total_tests = sum(r["tests"] for r in ordered)
    total_skipped = sum(r["skipped"] for r in ordered)
    failed = [r for r in ordered if not r["ok"]]
    for r in ordered:
        status = "OK  " if r["ok"] else "FAIL"
        skip_note = f" (skip={r['skipped']})" if r["skipped"] else ""
        print(f"{status} {r['path']:35s} {r['tests']:4d} tests{skip_note} [{r['seconds']:.2f}s]")
    for r in failed:
        print(f"\n=== FAIL {r['path']} ===\n{r['output']}", file=sys.stderr)

    wall = time.monotonic() - started
    if failed:
        print(f"\nFAILED: {len(failed)}/{len(ordered)} suites failed ({total_tests} tests in {wall:.2f}s)", file=sys.stderr)
        return 1
    print(f"\nOK: {len(ordered)} suites, {total_tests} tests ({total_skipped} skipped) in {wall:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
