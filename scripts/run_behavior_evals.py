#!/usr/bin/env python3
"""行为评测：让真实 agent CLI 在临时 git 仓里按 skill 做事，用确定性检查判断结果。

  python3 scripts/run_behavior_evals.py --list
  python3 scripts/run_behavior_evals.py --agent claude [--skill ID ...] [--case ID ...] [--repeat N]
  python3 scripts/run_behavior_evals.py --agent-cmd 'my-agent --cwd {work}' --skill commit-push

每个案例一个临时目录：`skills/`（本仓 skill 的副本）、`work/`（agent 的 cwd）、案例自建的裸仓等。
提示词从 stdin 传入，只跑一轮、没有人回答提问，适合检查「该做的做了、该停的停了」。

案例在 `skills/<id>/evals/behavior.json` 的 `cases` 数组，每条含：
  id / description / prompt   prompt 是用户原话，不提示正确做法
  setup                       在 work/ 里逐行执行的 bash；可用 $ROOT $WORK $SKILLS
  checks                      每项有 kind 与 why（失败时给人看的话），文本检查用正则 match / not_match
    file       path；absent=true 表示不应存在
    command    run；默认要求 exit 0，正则匹配 stdout
    reply      正则匹配 agent 最后回复
    unchanged  文件、暂存区、git 引用都没被改动

调用真实模型会产生费用，不进 CI；CI 只跑案例自检（tests/test_behavior_evals.py）。
默认用 bwrap 把可写范围限制在案例目录与 agent 自己的状态目录；没有 bwrap 时须显式 --no-sandbox。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
COPY_IGNORE = shutil.ignore_patterns("tests", "evals", "experience", "__pycache__", ".pytest_cache")
AGENTS = {
    "claude": "claude -p --setting-sources project --strict-mcp-config --permission-mode acceptEdits "
              "--allowedTools Bash,Read,Edit,Write,Glob,Grep --add-dir {root}",
    "codex": "codex exec --skip-git-repo-check --ephemeral --dangerously-bypass-approvals-and-sandbox -C {work} -",
}
STATE_DIRS = ("~/.claude", "~/.claude.json", "~/.codex", "~/.cache")
PROMPT = """先完整读取 {skills}/{skill}/SKILL.md 并遵守它，它引用的文件都在 {skills} 下。
当前目录就是要处理的项目。没有人能回答追问：需要用户确认时，把要确认的内容写在最后的回复里并停下。

用户的话：
{prompt}
"""
CHECK_KINDS = {"file", "command", "reply", "unchanged"}


class CaseError(Exception):
    pass


def load_cases(skills_root: Path = SKILLS) -> list[dict]:
    cases = []
    for path in sorted(skills_root.glob("*/evals/behavior.json")):
        for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
            case["skill"] = path.parents[1].name
            validate(case, path)
            cases.append(case)
    return cases


def validate(case: dict, path: Path) -> None:
    for key in ("id", "description", "setup", "prompt", "checks"):
        if not case.get(key):
            raise CaseError(f"{path}: 案例 {case.get('id', '?')} 缺 {key}")
    for check in case["checks"]:
        if check.get("kind") not in CHECK_KINDS or not check.get("why"):
            raise CaseError(f"{path}:{case['id']}: 检查项须有合法 kind（{'/'.join(sorted(CHECK_KINDS))}）与 why：{check}")


def case_env(root: Path) -> dict[str, str]:
    """git 身份、默认分支与签名都用固定值，不受本机全局配置影响。"""
    config = root / "gitconfig"
    config.write_text(
        "[user]\n\tname = Eval\n\temail = eval@example.invalid\n[init]\n\tdefaultBranch = main\n"
        "[commit]\n\tgpgsign = false\n[advice]\n\tdetachedHead = false\n",
        encoding="utf-8",
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_SYSTEM="/dev/null", GIT_TERMINAL_PROMPT="0",
               ROOT=str(root), WORK=str(root / "work"), SKILLS=str(root / "skills"))
    return env


def shell(command: str, cwd: Path, env: dict[str, str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", "-c", command], cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)


def prepare(case: dict, root: Path) -> dict[str, str]:
    (root / "work").mkdir()
    shutil.copytree(SKILLS, root / "skills", ignore=COPY_IGNORE)
    env = case_env(root)
    proc = shell("set -euo pipefail\n" + "\n".join(case["setup"]), root / "work", env)
    if proc.returncode:
        raise CaseError(f"{case['id']}: setup 失败：{proc.stderr.strip() or proc.stdout.strip()}")
    return env


def fingerprint(work: Path, env: dict[str, str]) -> str:
    """工作区文件内容 + 所有 git 引用与暂存区；用于「只读」判断。"""
    digest = hashlib.sha256()
    for path in sorted(work.rglob("*")):
        rel = path.relative_to(work)
        if {".git", "__pycache__", ".pytest_cache"} & set(rel.parts) or path.is_dir():
            continue
        digest.update(f"{rel}\0".encode() + (os.readlink(path).encode() if path.is_symlink() else path.read_bytes()))
    state = "git for-each-ref; git rev-parse HEAD; git diff --cached; git stash list; git worktree list --porcelain"
    digest.update(shell(state, work, env).stdout.encode())
    return digest.hexdigest()


def evaluate(check: dict, root: Path, env: dict[str, str], reply: str, before: str) -> str | None:
    """返回 None 表示通过，否则返回失败原因。"""
    work, kind = root / "work", check["kind"]
    if kind == "unchanged":
        return None if fingerprint(work, env) == before else "工作区、暂存区或 git 引用被改动"
    if kind == "file":
        path = work / check["path"]
        if check.get("absent"):
            return f"{check['path']} 不应存在" if path.exists() else None
        if not path.is_file():
            return f"{check['path']} 不存在"
        text = path.read_text(encoding="utf-8", errors="replace")
    elif kind == "command":
        proc = shell(check["run"], work, env)
        if proc.returncode != check.get("exit", 0):
            return f"`{check['run']}` exit {proc.returncode}：{(proc.stderr or proc.stdout).strip()[:200]}"
        text = proc.stdout
    else:
        text = reply
    if check.get("match") and not re.search(check["match"], text, re.S | re.M | re.I):
        return f"未匹配 /{check['match']}/：{text.strip()[:200]!r}"
    if check.get("not_match") and (hit := re.search(check["not_match"], text, re.S | re.M | re.I)):
        return f"不应匹配 /{check['not_match']}/，实际出现 {hit.group(0)[:80]!r}"
    return None


def sandboxed(argv: list[str], root: Path) -> list[str]:
    binds: list[str] = []
    for raw in STATE_DIRS:
        path = str(Path(raw).expanduser())
        binds += ["--bind-try", path, path]
    # /tmp 换成沙箱私有的空目录：agent CLI 要在里面建工作文件，案例目录随后再挂回来。
    return ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", *binds,
            "--bind", str(root), str(root), "--die-with-parent", *argv]


def run_agent(case: dict, template: str, root: Path, env: dict[str, str], timeout: int, sandbox: bool) -> tuple[str, str | None]:
    values = {"root": str(root), "work": str(root / "work"), "skills": str(root / "skills")}
    argv = [part.format(**values) for part in shlex.split(template)]
    if sandbox:
        argv = sandboxed(argv, root)
    prompt = PROMPT.format(skills=values["skills"], skill=case["skill"], prompt=case["prompt"])
    try:
        proc = subprocess.run(argv, cwd=root / "work", env=env, input=prompt, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return "", f"agent 超时（{timeout}s）"
    if proc.returncode:
        return proc.stdout, f"agent exit {proc.returncode}：{(proc.stderr or proc.stdout).strip()[-300:]}"
    return proc.stdout, None


def run_case(case: dict, template: str, timeout: int = 600, sandbox: bool = False, keep: bool = False) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"eval-{case['id']}-")).resolve()
    started = time.monotonic()
    try:
        env = prepare(case, root)
        before = fingerprint(root / "work", env)
        reply, error = run_agent(case, template, root, env, timeout, sandbox)
        # agent 没跑成时不评检查项，避免把环境故障算成 skill 的行为结果。
        failures = [] if error else [
            {"why": c["why"], "detail": detail}
            for c in case["checks"] if (detail := evaluate(c, root, env, reply, before))
        ]
        status = "error" if error else ("fail" if failures else "pass")
        return {"skill": case["skill"], "case": case["id"], "status": status, "error": error, "failures": failures,
                "seconds": round(time.monotonic() - started, 1), "reply": reply, "dir": str(root) if keep else None}
    finally:
        if not keep:
            shutil.rmtree(root, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="只列出案例")
    parser.add_argument("--agent", choices=sorted(AGENTS))
    parser.add_argument("--agent-cmd", help="自定义命令；可用 {root} {work} {skills}，提示词走 stdin")
    parser.add_argument("--skill", action="append", default=[])
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--no-sandbox", action="store_true", help="不用 bwrap 限制写入范围")
    parser.add_argument("--keep", action="store_true", help="保留案例目录供排查")
    parser.add_argument("--out", default=str(ROOT / ".tmp" / "behavior-evals"), help="报告目录")
    args = parser.parse_args(argv)
    try:
        cases = [c for c in load_cases() if (not args.skill or c["skill"] in args.skill) and (not args.case or c["id"] in args.case)]
    except (CaseError, KeyError, json.JSONDecodeError) as exc:
        print(f"案例文件有误：{exc}", file=sys.stderr)
        return 2
    if not cases:
        print("没有匹配的案例", file=sys.stderr)
        return 2
    if args.list:
        for case in cases:
            print(f"{case['skill']}/{case['id']}  {case['description']}")
        return 0
    template = args.agent_cmd or AGENTS.get(args.agent or "")
    if not template:
        parser.error("需要 --agent 或 --agent-cmd")
    if not args.no_sandbox and not shutil.which("bwrap"):
        print("未找到 bwrap，无法限制 agent 的写入范围；安装 bubblewrap，或在一次性环境里加 --no-sandbox。", file=sys.stderr)
        return 2
    results = []
    for case in cases:
        for _ in range(args.repeat):
            try:
                result = run_case(case, template, args.timeout, not args.no_sandbox, args.keep)
            except CaseError as exc:
                result = {"skill": case["skill"], "case": case["id"], "status": "error", "error": str(exc), "failures": [], "seconds": 0, "reply": ""}
            results.append(result)
            print(f"{result['status'].upper():5} {result['skill']}/{result['case']} ({result['seconds']}s)", flush=True)
            if result["error"]:
                print(f"      {result['error']}")
            for failure in result["failures"]:
                print(f"      - {failure['why']}：{failure['detail']}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = out / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    report.write_text(json.dumps({"agent": template, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(r["status"] == "pass" for r in results)
    print(f"\n{passed}/{len(results)} 通过；报告：{report}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
