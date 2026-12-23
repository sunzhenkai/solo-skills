#!/usr/bin/env python3
"""检查已安装 skill 的相对链接是否可达（安装态断链检查）。

仓内测试只能证明源码树里的链接有效；安装时若只装了部分 skill、改了目录结构或用同名私有版替换，
`../<other-skill>/references/x.md` 这类链接会在安装目录里失效。本脚本扫描安装目录下每个 skill 的
SKILL.md 与 references/，缺失目标逐条列出并以 1 退出。

  python3 scripts/check_installed_links.py [skills-dir] [--skill NAME ...]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
URL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|/|~)", re.IGNORECASE)
# `<占位>`、`{变量}`、`*` 是文档里的写法示例，不是真实路径。
PLACEHOLDER = re.compile(r"[<>{}*$]|\.\.\.")
# 上游镜像里随包带来的开发目录，不是运行时要读的正文。
SKIP_PARTS = {"patches", "evolutions", "evals", "tests", "experience", "examples", "node_modules"}


def runtime_docs(skill: Path) -> list[Path]:
    docs = [skill / "SKILL.md"]
    refs = skill / "references"
    if refs.is_dir():
        docs += [p for p in sorted(refs.rglob("*.md")) if not SKIP_PARTS & set(p.relative_to(skill).parts)]
    return docs


def broken_links(doc: Path) -> list[tuple[int, str]]:
    out, fenced = [], False
    for no, line in enumerate(doc.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        for target in LINK.findall(INLINE_CODE.sub("", line)):
            if URL.match(target) or PLACEHOLDER.search(target):
                continue
            # 不解析软链：安装目录可能是逐个 skill 的软链，`../` 应相对安装位置。
            if not os.path.exists(os.path.normpath(doc.parent / unquote(target))):
                out.append((no, target))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("skills_dir", nargs="?", default="~/.agents/skills")
    parser.add_argument("--skill", action="append", default=[], help="只检查指定 skill（可重复）")
    args = parser.parse_args(argv)
    root = Path(args.skills_dir).expanduser()
    skills = sorted(p.parent for p in root.glob("*/SKILL.md")) if root.is_dir() else []
    if args.skill:
        skills = [s for s in skills if s.name in set(args.skill)]
        missing = set(args.skill) - {s.name for s in skills}
        if missing:
            print(f"未安装：{', '.join(sorted(missing))}（{root}）", file=sys.stderr)
            return 2
    if not skills:
        print(f"没有可检查的 skill：{root}", file=sys.stderr)
        return 2
    count = 0
    for skill in skills:
        for doc in runtime_docs(skill):
            for no, target in broken_links(doc):
                count += 1
                print(f"MISS  {doc.relative_to(root)}:{no}  {target}")
    if count:
        print(f"\n{len(skills)} 个 skill 中有 {count} 条断链；确认被引用的 skill 已安装且目录结构与来源一致。", file=sys.stderr)
        return 1
    print(f"OK: {len(skills)} 个已安装 skill 的相对链接均可达（{root}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
