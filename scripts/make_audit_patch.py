#!/usr/bin/env python3
"""标准化生成并反向校验 audit/<skill>/patches/<slug>/change.patch（仅依赖标准库）。

消除手写 `git diff --no-index` 时在新增文件头残留本机绝对路径（/home/...、.worktrees/...、/tmp/...）的风险，
并自动执行 `git apply --check --recount -R` 验证补丁反向可应用。

用法：
  python3 scripts/make_audit_patch.py <skill-id> --out audit/<skill>/patches/<ts>-<slug>/change.patch
  python3 scripts/make_audit_patch.py <skill-id> --from-dir .tmp/snap/<skill> --out <path>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_HEADER_RE = re.compile(r"/home/|/Users/|/tmp/|\.worktrees/")


def _extract_from_ref(ref: str, skill: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    arch = subprocess.run(
        ["git", "-C", str(ROOT), "archive", ref, f"skills/{skill}"],
        capture_output=True,
        check=False,
    )
    if arch.returncode != 0:
        raise RuntimeError(f"git archive {ref} skills/{skill} 失败：{arch.stderr.decode('utf-8', 'replace').strip()}")
    untar = subprocess.run(
        ["tar", "-x", "--strip-components=2", "-C", str(dest)],
        input=arch.stdout,
        capture_output=True,
        check=False,
    )
    if untar.returncode != 0:
        raise RuntimeError(f"tar 解包失败：{untar.stderr.decode('utf-8', 'replace').strip()}")


def generate_patch(skill: str, base_dir: Path, cur_dir: Path, repo_root: Path = ROOT) -> str:
    proc = subprocess.run(
        ["git", "diff", "--no-index", "--binary", str(base_dir), str(cur_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"git diff --no-index 失败：{proc.stderr.strip()}")
    base_prefix = str(base_dir.resolve()).lstrip("/")
    cur_prefix = str(cur_dir.resolve()).lstrip("/")
    root_prefix = str(repo_root.resolve()).lstrip("/")
    out_lines: list[str] = []
    skip = False
    for line in proc.stdout.splitlines(keepends=True):
        if line.startswith("diff --git "):
            skip = "__pycache__" in line or ".pytest_cache" in line
        if skip:
            continue
        if line.startswith(("diff --git ", "--- ", "+++ ", "rename from ", "rename to ", "copy from ", "copy to ")):
            line = line.replace(f"a/{base_prefix}/", f"a/skills/{skill}/")
            line = line.replace(f"b/{base_prefix}/", f"b/skills/{skill}/")
            line = line.replace(f"a/{cur_prefix}/", f"a/skills/{skill}/")
            line = line.replace(f"b/{cur_prefix}/", f"b/skills/{skill}/")
            line = line.replace(f"a/{root_prefix}/", "a/")
            line = line.replace(f"b/{root_prefix}/", "b/")
            if FORBIDDEN_HEADER_RE.search(line):
                raise RuntimeError(f"补丁文件头仍含本机绝对路径或临时目录：{line.strip()}")
        out_lines.append(line)
    return "".join(out_lines)


def changed_files(patch_text: str) -> list[str]:
    files: set[str] = set()
    for line in patch_text.splitlines():
        if line.startswith("diff --git "):
            target = line.split()[-1]
            files.add(target[2:] if target.startswith("b/") else target)
    return sorted(files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("skill", help="skill ID（skills/<skill>）")
    parser.add_argument("--out", required=True, help="输出 change.patch 路径")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--from-ref", default="HEAD", help="基线 git ref（默认 HEAD）")
    src.add_argument("--from-dir", default=None, help="增量基线快照目录（如 .tmp/snap/<skill>）")
    parser.add_argument("--no-check", action="store_true", help="跳过反向 git apply 校验")
    args = parser.parse_args(argv)

    cur_dir = (ROOT / "skills" / args.skill).resolve()
    if not cur_dir.is_dir():
        print(f"error: skill 目录不存在: {cur_dir}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        if args.from_dir:
            base_dir = Path(args.from_dir).expanduser().resolve()
            if not base_dir.is_dir():
                print(f"error: 快照目录不存在: {base_dir}", file=sys.stderr)
                return 2
        else:
            base_dir = Path(tmp) / args.skill
            _extract_from_ref(args.from_ref, args.skill, base_dir)
        patch_text = generate_patch(args.skill, base_dir, cur_dir)

    if not patch_text.strip():
        print(f"error: skills/{args.skill} 相对基线无变更", file=sys.stderr)
        return 1

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(patch_text, encoding="utf-8")

    reverse_status = "skipped"
    if not args.no_check:
        chk = subprocess.run(
            ["git", "-C", str(ROOT), "apply", "--check", "--recount", "-R", str(out_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if chk.returncode != 0:
            print(f"error: 反向应用校验失败：{chk.stderr.strip()}", file=sys.stderr)
            return 1
        reverse_status = "pass"

    print(
        json.dumps(
            {
                "ok": True,
                "skill": args.skill,
                "out": str(out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path),
                "files": changed_files(patch_text),
                "bytes": len(patch_text.encode("utf-8")),
                "reverse_check": reverse_status,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
