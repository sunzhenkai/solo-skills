#!/usr/bin/env python3
"""Deterministic verification evidence recorder (stdlib-only, optional tool).

Commands:
  record_evidence.py run <task-dir> --name NAME --cwd WORKTREE [--timeout SEC] -- <cmd...>
  record_evidence.py check <task-dir> [--worktree WORKTREE] [--expected-fingerprint FP] [--name NAME ...]

Records real command output, exit code, output SHA-256 and full worktree content identity
(HEAD + staged/unstaged tracked diff + non-ignored untracked files) to <task-dir>/evidence/<name>.json.
When no worktree or expected fingerprint is provided to `check`, reports `freshness: "unverified"`
with `ok: false` rather than downgrading to a full pass.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

SCHEMA = "taskrail.evidence.v1"
SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
TAIL_LINES = 40


class EvidenceError(Exception):
    pass


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, check=False)


def worktree_identity(cwd: Path) -> dict:
    """Capture full content identity of a git worktree (HEAD + staged/unstaged + untracked)."""
    inside = _git(cwd, "rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0 or inside.stdout.strip() != b"true":
        return {"available": False}
    head_proc = _git(cwd, "rev-parse", "HEAD")
    head = head_proc.stdout.decode("utf-8", errors="replace").strip() if head_proc.returncode == 0 else "UNBORN"

    cached = _git(cwd, "diff", "--cached", "--binary").stdout
    working = _git(cwd, "diff", "--binary").stdout
    if head != "UNBORN":
        vs_head = _git(cwd, "diff", "HEAD", "--binary").stdout
    else:
        vs_head = b""
    tracked_blob = b"\0--CACHED--\0" + cached + b"\0--WORK--\0" + working + b"\0--HEAD--\0" + vs_head
    tracked_diff_sha256 = sha256_bytes(tracked_blob)

    untracked_raw = _git(cwd, "ls-files", "--others", "--exclude-standard", "-z").stdout
    untracked_raw_paths = sorted(p for p in untracked_raw.split(b"\0") if p)
    manifest: list[list[str]] = []
    for raw_rel in untracked_raw_paths:
        target = cwd / os.fsdecode(raw_rel)
        if target.is_symlink():
            link_raw = os.fsencode(os.readlink(target))
            digest = sha256_bytes(b"symlink:" + link_raw)
        elif target.is_file():
            digest = sha256_bytes(target.read_bytes())
        else:
            continue
        manifest.append([raw_rel.hex(), digest])
    untracked_manifest_sha256 = sha256_bytes(
        json.dumps(manifest, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    )

    dirty = bool(cached or working or vs_head or manifest)
    fp_payload = json.dumps(
        {
            "head": head,
            "tracked_diff_sha256": tracked_diff_sha256,
            "untracked_manifest_sha256": untracked_manifest_sha256,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return {
        "available": True,
        "head": head,
        "dirty": dirty,
        "tracked_diff_sha256": tracked_diff_sha256,
        "untracked_manifest_sha256": untracked_manifest_sha256,
        "worktree_fingerprint": "sha256:" + hashlib.sha256(fp_payload).hexdigest()[:16],
    }


def run_evidence(task_dir: Path, name: str, cwd: Path, cmd: list[str], timeout: int) -> tuple[dict, int]:
    if not SAFE_NAME.fullmatch(name):
        raise EvidenceError("evidence name must match ^[a-z0-9][a-z0-9._-]{0,79}$")
    if not cwd.is_dir():
        raise EvidenceError(f"cwd does not exist: {cwd}")
    if not cmd:
        raise EvidenceError("command is required after --")

    before = worktree_identity(cwd)
    started = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout if timeout > 0 else None,
            check=False,
        )
        output = proc.stdout or b""
        exit_code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        output = (exc.stdout or b"") + (exc.stderr or b"")
        exit_code = 124
    duration_ms = int((time.monotonic() - started) * 1000)
    after = worktree_identity(cwd)

    git_info = dict(after)
    if before.get("available") and after.get("available"):
        git_info["mutated_during_run"] = before["worktree_fingerprint"] != after["worktree_fingerprint"]

    ev_dir = task_dir / "evidence"
    log_rel = f"evidence/{name}.log"
    json_path = ev_dir / f"{name}.json"
    atomic_write_bytes(task_dir / log_rel, output)

    text_lines = output.decode("utf-8", errors="replace").splitlines()
    record = {
        "schema": SCHEMA,
        "name": name,
        "cmd": cmd,
        "cwd": str(cwd),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_ms": duration_ms,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output_sha256": sha256_bytes(output),
        "log": log_rel,
        "tail": text_lines[-TAIL_LINES:],
        "git": git_info,
    }
    atomic_write_bytes(json_path, (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    mutated = bool(git_info.get("mutated_during_run", False))
    ok = exit_code == 0 and not mutated
    return_code = exit_code if exit_code != 0 else (1 if mutated else 0)
    out = {
        "ok": ok,
        "record": str(json_path),
        "log": str(task_dir / log_rel),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "output_sha256": record["output_sha256"],
        "worktree_fingerprint": git_info.get("worktree_fingerprint"),
        "dirty": git_info.get("dirty"),
        "mutated_during_run": mutated,
    }
    if mutated:
        out["error"] = "命令执行期间改动了 worktree（mutated_during_run），证据不可信"
    return out, return_code


def check_evidence(
    task_dir: Path,
    worktree: Path | None,
    expected_fp: str | None,
    names: list[str],
) -> dict:
    ev_dir = task_dir / "evidence"
    if not ev_dir.is_dir():
        return {"ok": False, "freshness": "missing", "checks_passed": False, "errors": [f"evidence dir missing: {ev_dir}"], "records": []}

    records: list[tuple[Path, dict]] = []
    if names:
        for name in names:
            if not SAFE_NAME.fullmatch(name):
                return {"ok": False, "freshness": "error", "checks_passed": False, "errors": [f"invalid evidence name: {name}"], "records": []}
            path = ev_dir / f"{name}.json"
            if not path.is_file():
                return {"ok": False, "freshness": "missing", "checks_passed": False, "errors": [f"evidence record missing: {path}"], "records": []}
            records.append((path, json.loads(path.read_text(encoding="utf-8"))))
    else:
        for path in sorted(ev_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict) and data.get("schema") == SCHEMA:
                records.append((path, data))

    if not records:
        return {"ok": False, "freshness": "missing", "checks_passed": False, "errors": ["no recorded evidence found"], "records": []}

    live_fp: str | None = None
    freshness_source: str | None = None
    if worktree is not None:
        ident = worktree_identity(worktree)
        if not ident.get("available"):
            return {
                "ok": False,
                "freshness": "unverified",
                "checks_passed": False,
                "errors": [f"worktree is not a git repository: {worktree}"],
                "records": [],
            }
        live_fp = ident["worktree_fingerprint"]
        freshness_source = str(worktree)
    elif expected_fp:
        live_fp = expected_fp.strip().lower()
        freshness_source = "expected_fingerprint"

    check_errors: list[str] = []
    stale_errors: list[str] = []
    unverified_reasons: list[str] = []
    summaries: list[dict] = []

    for path, rec in records:
        name = str(rec.get("name", path.stem))
        exit_code = rec.get("exit_code")
        if exit_code != 0:
            check_errors.append(f"{name}: exit_code={exit_code}")
        log_rel = rec.get("log")
        if not isinstance(log_rel, str):
            check_errors.append(f"{name}: missing log path")
        else:
            log_path = (task_dir / log_rel).resolve()
            try:
                log_path.relative_to(task_dir.resolve())
            except ValueError:
                check_errors.append(f"{name}: log path escapes task_dir")
            else:
                if not log_path.is_file():
                    check_errors.append(f"{name}: missing log file {log_rel}")
                elif sha256_bytes(log_path.read_bytes()) != rec.get("output_sha256"):
                    check_errors.append(f"{name}: log output_sha256 mismatch (tampered)")

        rec_git = rec.get("git") if isinstance(rec.get("git"), dict) else {}
        if rec_git.get("mutated_during_run"):
            check_errors.append(f"{name}: 命令执行期间改动了 worktree（mutated_during_run），证据不可信")
        rec_fp = rec_git.get("worktree_fingerprint")
        rec_freshness = "unverified"
        if live_fp is None:
            unverified_reasons.append(f"{name}: 未提供 --worktree 或 --expected-fingerprint，新鲜度未验证")
        elif not rec_fp:
            unverified_reasons.append(f"{name}: 证据缺少 worktree_fingerprint（非 git 目录录制），新鲜度未验证")
        elif str(rec_fp).lower() != live_fp:
            rec_freshness = "stale"
            stale_errors.append(f"{name}: 证据已过期（记录 {rec_fp} != 当前 {live_fp}）")
        else:
            rec_freshness = "verified"

        summaries.append(
            {
                "name": name,
                "exit_code": exit_code,
                "worktree_fingerprint": rec_fp,
                "dirty": rec_git.get("dirty"),
                "mutated_during_run": rec_git.get("mutated_during_run", False),
                "freshness": rec_freshness,
            }
        )

    checks_passed = not check_errors
    if stale_errors:
        freshness = "stale"
    elif unverified_reasons:
        freshness = "unverified"
    else:
        freshness = "verified"
    errors = check_errors + stale_errors + unverified_reasons
    return {
        "ok": checks_passed and freshness == "verified",
        "checks_passed": checks_passed,
        "freshness": freshness,
        "live_fingerprint": live_fp,
        "freshness_source": freshness_source,
        "errors": errors,
        "records": summaries,
    }


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    trailing_cmd: list[str] = []
    if "--" in raw_argv:
        sep = raw_argv.index("--")
        trailing_cmd = raw_argv[sep + 1:]
        raw_argv = raw_argv[:sep]

    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run")
    run_p.add_argument("task_dir")
    run_p.add_argument("--name", required=True)
    run_p.add_argument("--cwd", required=True)
    run_p.add_argument("--timeout", type=int, default=600)

    chk_p = sub.add_parser("check")
    chk_p.add_argument("task_dir")
    chk_p.add_argument("--worktree", default=None)
    chk_p.add_argument("--expected-fingerprint", default=None)
    chk_p.add_argument("--name", action="append", default=[])

    args = parser.parse_args(raw_argv)
    try:
        task_dir = Path(args.task_dir).expanduser().resolve()
        if args.command == "run":
            result, code = run_evidence(task_dir, args.name, Path(args.cwd).expanduser().resolve(), trailing_cmd, args.timeout)
        else:
            wt = Path(args.worktree).expanduser().resolve() if args.worktree else None
            result = check_evidence(task_dir, wt, args.expected_fingerprint, args.name)
            code = 0 if result["ok"] else 1
    except (EvidenceError, OSError, json.JSONDecodeError, UnicodeError) as exc:
        result = {"ok": False, "error": str(exc)}
        code = 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
