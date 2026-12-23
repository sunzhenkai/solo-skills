#!/usr/bin/env python3
"""阻止具体项目名泄漏进 solo-skills 的 skills/**、audit/**、docs/** 与根文档（示例、测试、经验记录）。

读取仓库根的 .project-denylist（一行一词，# 注释），在目标目录下的文本文件里
大小写不敏感、按词边界（前后不是字母或数字；下划线视作分隔符）匹配；命中打印 file:line 并以 1 退出。
行内含 `project-name-allow` 的命中被放行；`patches/*/change.patch` 属不可变历史/脱敏 diff，跳过（生产文件与 proposal/result 照常扫描）。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOW_MARKER = "project-name-allow"
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache"}
PATCH_FORBIDDEN_HEADER = re.compile(r"/home/|/Users/|\.worktrees/")
PATCH_TMP_HEADER = re.compile(r"/tmp/")
PATCH_TMP_CUTOFF = "20261201"


def load_denylist(path: Path) -> list[str]:
    terms = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            terms.append(line)
    return terms


def build_pattern(terms: list[str]) -> re.Pattern[str]:
    alts = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z0-9])(?:{alts})(?![A-Za-z0-9])", re.IGNORECASE)


def _is_patch_diff(path: Path) -> bool:
    return path.name == "change.patch" and "patches" in path.parts


def iter_files(base: Path, exclude: set[Path]):
    if base.is_file():
        if base.resolve() not in exclude and not _is_patch_diff(base):
            yield base
        return
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.resolve() in exclude or _is_patch_diff(path):
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(base).parts):
            continue
        yield path


def scan(roots: list[Path], pattern: re.Pattern[str], exclude: set[Path]) -> list[str]:
    hits = []
    for base in roots:
        for path in iter_files(base, exclude):
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue  # 二进制或不可读文件跳过
            for lineno, line in enumerate(text.splitlines(), 1):
                if ALLOW_MARKER in line:
                    continue
                for m in pattern.finditer(line):
                    rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
                    hits.append(f"{rel}:{lineno}: {m.group(0)!r}: {line.strip()[:160]}")
    return hits


def scan_patch_headers(roots: list[Path]) -> list[str]:
    """扫描 audit/*/patches/*/change.patch 文件头，拦截本机绝对路径与工作树泄漏（不扫历史正文）。"""
    hits: list[str] = []
    seen: set[Path] = set()
    for base in roots:
        candidates = [base] if base.is_file() else sorted(base.rglob("change.patch"))
        for path in candidates:
            resolved = path.resolve()
            if resolved in seen or not path.is_file() or not _is_patch_diff(path):
                continue
            seen.add(resolved)
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            check_tmp = path.parent.name >= PATCH_TMP_CUTOFF
            for lineno, line in enumerate(text.splitlines(), 1):
                if not line.startswith(("diff ", "--- ", "+++ ")):
                    continue
                if ALLOW_MARKER in line:
                    continue
                m = PATCH_FORBIDDEN_HEADER.search(line) or (PATCH_TMP_HEADER.search(line) if check_tmp else None)
                if m:
                    rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
                    hits.append(f"{rel}:{lineno}: 补丁文件头含本机路径 {m.group(0)!r}: {line.strip()[:160]}")
    return hits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["skills", "audit", "docs", "tests", "scripts", "README.md", "AGENTS.md", "Makefile"], help="扫描目录或文件（默认 skills audit docs tests scripts README.md AGENTS.md Makefile）")
    parser.add_argument("--denylist", default=str(ROOT / ".project-denylist"))
    args = parser.parse_args(argv)
    denylist = Path(args.denylist).resolve()
    terms = load_denylist(denylist)
    if not terms:
        print("denylist 为空", file=sys.stderr)
        return 2
    roots = [(ROOT / p).resolve() if not Path(p).is_absolute() else Path(p) for p in args.paths]
    roots = [r for r in roots if r.exists()]
    hits = scan(roots, build_pattern(terms), {denylist})
    header_hits = scan_patch_headers(roots)
    for h in hits + header_hits:
        print(h)
    if hits or header_hits:
        if hits:
            print(f"\n发现 {len(hits)} 处具体项目名；请改为中性写法，或在该行加 `{ALLOW_MARKER}`。", file=sys.stderr)
        if header_hits:
            print(f"\n发现 {len(header_hits)} 处 change.patch 文件头含本机绝对路径或 .worktrees/；请用 scripts/make_audit_patch.py 重新生成。", file=sys.stderr)
        return 1
    scanned = ", ".join(map(str, args.paths))
    print(f"OK: 未发现 denylist 项目名与补丁路径污染（{len(terms)} 个词，扫描 {scanned}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
