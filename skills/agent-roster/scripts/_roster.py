#!/usr/bin/env python3
"""roster 数据位置的公共解析：读 ~/.config/agent-roster/config.yaml 的 data_root。

只解析单行 `data_root: <path>`（不支持任意 YAML），缺文件或缺键时给出可操作的报错。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

CONFIG = Path.home() / ".config" / "agent-roster" / "config.yaml"


def data_root() -> Path:
    if not CONFIG.exists():
        print(f"error: 找不到 {CONFIG}——先建立并写明 data_root", file=sys.stderr)
        raise SystemExit(2)
    for line in CONFIG.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*data_root\s*:\s*(\S+)", line)
        if m and not line.strip().startswith("#"):
            return Path(os.path.expanduser(m.group(1)))
    print(f"error: {CONFIG} 里没有 data_root 键", file=sys.stderr)
    raise SystemExit(2)


def agents_dir() -> Path:
    return data_root() / "agents"


def traces_dir() -> Path:
    return agents_dir() / "traces"


# Agent Kind 唯一事实源：供 list_assignments / retry_check 等共享
KIND_CLI_CANDIDATES: dict[str, tuple[str, ...]] = {
    "claude": ("claude",),
    "codex": ("codex",),
    "gemini": ("gemini",),
    "cursor": ("cursor-agent",),
    "opencode": ("opencode",),
    "qwen": ("qwen",),
    "qoder": ("qodercn", "qoder"),
    "kiro": ("kiro-cli-chat", "kiro-cli"),
    "copilot": ("copilot",),
    "pi": ("pi",),
}

ADAPTER_MARKERS: dict[str, list[str]] = {
    "claude": ["claude-agent-acp"],
    "codex": ["codex-acp"],
    "opencode": ["opencode"],
    "qwen": ["qwen", "--acp"],
    "qoder": ["qodercn", "--acp"],
    "pi": ["pi-acp"],
    "cursor": ["cursor-agent"],
    "kiro": ["kiro-cli-chat"],
    "gemini": ["gemini", "--acp"],
    "copilot": ["copilot", "--acp"],
}


def load_run_status(run_dir: Path) -> dict | None:
    """安全读取 run_dir/status.json；缺失或损坏时向 stderr 报清晰错误并返回 None。"""
    status_path = run_dir / "status.json"
    if not status_path.is_file():
        print(f"error: 缺少 {status_path}（run 可能未完成启动）", file=sys.stderr)
        return None
    try:
        data = json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: 无法解析 {status_path}: {exc}", file=sys.stderr)
        return None
    if not isinstance(data, dict):
        print(f"error: {status_path} 不是 JSON 对象", file=sys.stderr)
        return None
    return data
