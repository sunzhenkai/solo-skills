#!/usr/bin/env python3
"""Atomic task-state updates, derived indexes and conservative reconciliation.

Commands:
  task_state.py init <workspace> <task-id> --title TITLE [--criterion TEXT] [--parent PARENT-ID] [--confirm-mode MODE]
  task_state.py update <workspace> <task-path> [--status STATUS] [--current-ref REF] [--confirm-mode MODE]
                     [--execution direct|openspec] [--driver NAME] [--criterion TEXT] [--next TEXT]
  task_state.py claim <workspace> <task-path> --owner WORKER-ID
  task_state.py release <workspace> <task-path> [--owner WORKER-ID] [--force]
  task_state.py rebuild-index <workspace>
  task_state.py reconcile <workspace> <task-path> [--repair] [--json]
  task_state.py approval-digest <workspace> <task-path> [--stamp]
  task_state.py summary <workspace> [--json]

<task-path> is a task id or <parent-id>/subtasks/<child-id>, relative to tasks/ongoing/.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

try:
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
DRIVER = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}-driver$")
STATUSES = {"pending", "active", "blocked", "done", "archived"}
REFS = {"intent", "plan", "explore", "diagnose", "grill", "design", "approve", "decompose", "execute", "review", "verify", "close"}
REF_ALIASES = {"intake": "intent"}
PLACEHOLDER_SUMMARIES = {"todo", "tbd", "待补充", "待填写", "待补"}
EXECUTIONS = {"direct", "openspec"}
CONFIRM_MODES = {"human", "goal"}
PLACEHOLDER_STEPS = ("明确当前最小实施与验证步骤", "<动作>")
PREFLIGHT_FIELDS = ("验收对照", "关键前提", "基线", "出错后果")
CARRIED_FIELD = "带入未决"
PREFLIGHT_LABEL = re.compile(
    rf"^\s*[-*]?\s*\**({'|'.join((*PREFLIGHT_FIELDS, CARRIED_FIELD))})\**\s*(?:[（(][^）)\n]*[）)])?\s*[:：]\**", re.M
)
UNFILLED = re.compile(r"^(?:待(?:填写|补充?|确认|明确|定)|todo\b|tbd\b|<[^>]*>$)|待填写", re.I)
UNPROVEN = re.compile(
    r"(?<!无)(?<!没有)(?<!非)(?:[待未](?:核实|验证|实测|确认|查证)|暂未(?:确认|核实|验证)|"
    r"仅(?:假设|推测|猜测|估计)|(?<![A-Za-z])(?:unverified|unconfirmed|assumed|tbd|todo)(?![A-Za-z]))",
    re.I,
)
# 与 taskflow/scripts/check_handoff.py 的同名规则保持一致：skill 各自独立安装，不互相 import。
VERDICT_ONLY = re.compile(
    r"^[#\s>*-]*(?:审批|批准|评审|实际|最终|复审|变更|更新)?(?:结论|决定|裁决|批复)\**[ \t]*(?:[:：]\**[ \t]*(.*))?$",
    re.M,
)
STATUS_RESULT = re.compile(
    r"^[#\s>*-]*(?:审批|批准|评审|实际|最终|复审)?(?:状态|结果|意见)\**[ \t]*(?:[:：]\**[ \t]*(.*))?$",
    re.M,
)
EXACT_APPROVED = re.compile(r"^(?:已(?:获)?批准|批准通过|已放行|已通过|approved)(?:\s*[（(]([^）)\n]*)[）)])?\s*$", re.I)
DISQUALIFY_VERDICT = re.compile(
    r"驳回|拒绝|不同意|暂缓|暂不|草稿|讨论中|有条件|附[加设]?条件|前置条件|条件(?:通过|批准|放行)|待定|过期|失效|前提|但(?:未|不)|"
    r"(?:待|须|需)[^\n]*(?:后|再)|"
    r"(?<!无)(?<!没有)[未不待](?:获)?(?:批准|放行|通过|确认|审批)|"
    r"(?<![A-Za-z])(?:reject(?:ed)?|revoked|not\s+approved|pending|stale|tbd|wip|draft|conditional|subject\s+to|on\s+hold|false)(?![A-Za-z])",
    re.I,
)
STANDALONE_REJECT = re.compile(
    r"^[#\s>*-]*(?:驳回|拒绝|不同意|暂缓|暂不批准|已作废|作废|撤销|取消批准|"
    r"(?:reject(?:ed)?|revoked|not\s+approved|stale|on\s+hold)(?![A-Za-z]))",
    re.I,
)
NOTE_LINE = re.compile(r"^[#\s>*-]*(?:备注|附注|说明|note|notes)\**[ \t]*[:：]", re.I)
LEGACY_APPROVED_HEADING = re.compile(r"^#\s+(?:parent\s+)?approved\s*$", re.I)
APPROVAL_FINGERPRINT_LINE = re.compile(
    r"^[#\s>*-]*(?:批准指纹|approval_fingerprint)\**[ \t]*[:：]\**[ \t]*`?(sha256:[0-9a-f]{16,64})`?\**[ \t]*$",
    re.M | re.I,
)
PLAN_APPROVAL_FIELDS = ("验收对照", "出错后果")
SUMMARY_VERIFY_HEADING = re.compile(r"^##\s+(?:结果与验证|验证|结果与验收|变更后补充验证[^\n]*)\s*$", re.M)
ZERO_COUNT_PHRASE = re.compile(
    r"(?:无|没有|(?<!\d)0\s*)(?:回归|差异|告警|报错|错误|失败|异常|errors?|failures?|warnings?)",
    re.I,
)
SUMMARY_UNRUN_OR_FAIL = re.compile(
    r"尚未|未运行|未执行|未测试|未验证|未通过|不通过|失败|报错|待验证|待补充|待填写|待补|"
    r"(?<![A-Za-z])(?:skipped|not\s+run|not\s+tested|todo|tbd|fail(?:ed|ures?)?)(?![A-Za-z])",
    re.I,
)
SUMMARY_ACTION = re.compile(
    r"`[^`]+`|evidence/|运行|执行|实跑|实测|核对|对比|复现|集成|回归|验收|检查|端到端|冒烟|"
    r"(?<![A-Za-z])(?:curl|pytest|unittest|make|go\s+test|npm|pnpm|cargo|vitest|jest|playwright)(?![A-Za-z])",
    re.I,
)
SUMMARY_OUTCOME = re.compile(
    r"(?<!未)(?<!不)(?:通过|全过|一致|成功|已复现|已修复|确认正常)|"
    r"(?:无|没有|(?<!\d)0\s*)(?:回归|差异|告警|报错|错误|失败|异常|errors?|failures?|warnings?)|"
    r"(?<![A-Za-z])(?:pass(?:ed)?|exit\s*0)(?![A-Za-z])|\b([1-9]\d*)/\1\b",
    re.I,
)
RATIO_FRACTION = re.compile(r"(?<![A-Za-z0-9_./-])(\d+)/(\d+)(?![A-Za-z0-9_./-])")
CARRIED_EXCUSE = re.compile(
    r"^(?:ok|yes|no|na|n/a|none|pass|skip|tbd|todo|稍后|后续|先跳过|跳过|不阻塞|不影响|没问题|无问题|没有问题|这没有问题|暂无|略|待定)[。.!！]?$",
    re.I,
)
HIGH_SEVERITY = re.compile(r"^(?:blocker|major|p0|p1)$", re.I)
HIGH_SEVERITY_INLINE = re.compile(r"(?<![A-Za-z0-9])(?:blocker|major|p0|p1)(?![A-Za-z0-9])", re.I)
TASK_SOFT_BUDGET = 6144
CONTEXT_SOFT_BUDGET = 8192


class StateError(Exception):
    pass


@contextmanager
def state_lock(workspace: Path):
    path = workspace / "tasks" / ".taskrail.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def valid_id(value: str) -> bool:
    return bool(SAFE_ID.fullmatch(value))


def split_task_path(value: str) -> tuple[str, str | None, str]:
    parts = value.strip("/").split("/")
    if len(parts) == 1 and valid_id(parts[0]):
        return parts[0], None, parts[0]
    if len(parts) == 3 and parts[1] == "subtasks" and valid_id(parts[0]) and valid_id(parts[2]):
        return parts[2], parts[0], parts[2]
    raise StateError("task path must be <task-id> or <parent-id>/subtasks/<child-id>")


def task_dir(workspace: Path, value: str) -> Path:
    _, parent, _ = split_task_path(value)
    relative = f"{parent}/subtasks/{Path(value).name}" if parent else value
    return workspace / "tasks" / "ongoing" / relative


def unquote_scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        try:
            parsed = json.loads(value)
            if isinstance(parsed, str):
                return parsed
        except json.JSONDecodeError:
            pass
        return value[1:-1]
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def parse_task(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not match:
        raise StateError(f"TASK.md has no valid frontmatter: {path}")
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        item = re.match(r"^([a-z0-9_-]+):\s*(.*)$", line)
        if item:
            meta[item.group(1)] = unquote_scalar(item.group(2))
    return meta, text


def scalar(value: str | None) -> str:
    if value is None:
        return "null"
    return json.dumps(value, ensure_ascii=False)


def render(meta: dict[str, str], body: str) -> str:
    order = ["slug", "parent", "status", "claimed_by", "claimed_at", "current_ref", "confirm_mode", "execution", "driver", "criterion", "created", "updated"]
    ordered_keys = [key for key in order if key in meta] + [key for key in meta if key not in order]
    lines = ["---"]
    for key in ordered_keys:
        value = meta[key]
        if key in {"slug", "parent", "status", "claimed_by", "claimed_at", "current_ref", "confirm_mode", "execution", "driver", "created", "updated"}:
            rendered = "null" if value in {"", "null", "None"} else value
        else:
            rendered = scalar(value)
        lines.append(f"{key}: {rendered}")
    lines.append("---")
    return "\n".join(lines) + "\n" + body


def init_task(workspace: Path, task_id: str, title: str, criterion: str, parent: str | None, confirm_mode: str | None) -> Path:
    if not valid_id(task_id):
        raise StateError("task id must be lowercase kebab-case")
    if confirm_mode is not None and confirm_mode not in CONFIRM_MODES:
        raise StateError(f"invalid confirm_mode: {confirm_mode}")
    inherited_mode = "human"
    if parent:
        if not valid_id(parent):
            raise StateError("parent id must be lowercase kebab-case")
        parent_task = workspace / "tasks" / "ongoing" / parent / "TASK.md"
        if not parent_task.is_file():
            raise StateError(f"parent task does not exist: {parent_task}")
        inherited_mode = parse_task(parent_task)[0].get("confirm_mode", "human")
        if inherited_mode not in CONFIRM_MODES:
            raise StateError(f"parent has invalid confirm_mode: {inherited_mode}")
    value = f"{parent}/subtasks/{task_id}" if parent else task_id
    target = task_dir(workspace, value)
    task_md = target / "TASK.md"
    if task_md.exists():
        raise StateError(f"task already exists; resume it instead: {task_md}")
    today = date.today().isoformat()
    meta = {
        "slug": task_id,
        "parent": parent or "null",
        "status": "pending" if parent else "active",
        "current_ref": "null" if parent else "intent",
        "confirm_mode": (confirm_mode or inherited_mode) if parent else (confirm_mode or "human"),
        "execution": "null",
        "driver": "null",
        "criterion": criterion,
        "created": today,
        "updated": today,
    }
    if parent:
        meta["claimed_by"] = "null"
        meta["claimed_at"] = "null"
    body = f"""
# {title}

## 目标
{title}

## 完成判据
{criterion or "待明确；未明确前不得进入 execute。"}

## 下一动作
{"等待父任务路线图中的依赖就绪。" if parent else "确认意图并选择第一个需要的 reference。"}

## 涉及仓库
| repo_id | source_repo | worktree | branch | base |
|---|---|---|---|---|

## 产物指针
- PLAN.md
"""
    intent_status = "not-required" if parent else "pending"
    with state_lock(workspace):
        if task_md.exists():
            raise StateError(f"task already exists; resume it instead: {task_md}")
        atomic_write(task_md, render(meta, body))
        plan_body = (
            f"# 计划：{title}\n\n"
            "## 当前步骤\n"
            "- [ ] 明确当前最小实施与验证步骤。\n\n"
            "## 开工前提\n"
            "- 验收对照：待填写\n"
            "- 关键前提：待填写\n"
            "- 基线：待填写\n"
            "- 出错后果：待填写\n"
            "- 带入未决：无\n\n"
            "## 实施确认\n"
            "- 状态：pending\n"
            "- 依据：待确认\n"
            "- 范围：待明确\n"
        )
        atomic_write(target / "PLAN.md", plan_body)
        (target / "context").mkdir(exist_ok=True)
        atomic_write(target / "context" / "current.md", f"# 当前事实与假设\n\n## 意图\n- 确认状态：{intent_status}\n")
        rebuild_index(workspace)
    return task_md


def update_task(workspace: Path, value: str, changes: dict[str, str], next_action: str | None) -> tuple[Path, list[str]]:
    """Return TASK.md and the documents whose confirmation was reset by this update."""
    task_md = task_dir(workspace, value) / "TASK.md"
    if not task_md.is_file():
        raise StateError(f"task does not exist: {task_md}")
    with state_lock(workspace):
        meta, text = parse_task(task_md)
        parent_err = parent_consistency_error(task_md.parent, workspace, meta)
        if parent_err:
            raise StateError(parent_err)
        old_criterion = "" if meta.get("criterion", "") in {"null", "None"} else meta.get("criterion", "").strip()
        was_closed = meta.get("status") in {"done", "archived"}
        normalized_changes = dict(changes)
        for key, item in list(normalized_changes.items()):
            if key == "status" and item not in STATUSES:
                raise StateError(f"invalid status: {item}")
            if key == "current_ref":
                item = REF_ALIASES.get(item, item)
                if item not in REFS | {"null"}:
                    raise StateError(f"invalid current_ref: {item}")
                normalized_changes[key] = item
            if key == "confirm_mode" and item not in CONFIRM_MODES:
                raise StateError(f"invalid confirm_mode: {item}")
            if key == "execution" and item not in EXECUTIONS | {"null"}:
                raise StateError(f"invalid execution: {item}")
            if key == "driver" and item not in {"null", "None", ""}:
                _, parent_slug, child_slug = split_task_path(value)
                allowed_drivers = {f"{child_slug}-driver"}
                if parent_slug:
                    allowed_drivers.add(f"{parent_slug}--{child_slug}-driver")
                if not DRIVER.fullmatch(item) or item not in allowed_drivers:
                    raise StateError(f"driver must be one of {sorted(allowed_drivers)!r} or null")
            meta[key] = item
        target_ref = normalized_changes.get("current_ref")
        stale_reason = None
        if old_criterion and meta.get("criterion", "").strip() != old_criterion:
            stale_reason = "criterion 已变更"
        elif was_closed and meta.get("status") == "active" and target_ref != "close":  # close 是 reconcile 修复误标的 done
            stale_reason = "任务已重开"
        if stale_reason:
            if normalized_changes.get("status") == "done":
                raise StateError(f"{stale_reason}：须先重新确认并补充新轮次验证，不能同次标 done")
            blocked_refs = {"plan", "execute", "verify", "close"} if is_root(meta) else {"execute", "verify", "close"}
            if target_ref in blocked_refs:
                raise StateError(
                    f"{stale_reason}: apply this change without --current-ref {target_ref} (criterion or status first), "
                    "confirm the intent and plan again, then switch"
                )
            if target_ref is None and meta.get("current_ref") in {"execute", "verify", "close"}:
                meta["current_ref"] = "intent" if is_root(meta) else "plan"
        if target_ref in {"plan", "execute"}:
            check_intent_gate(task_md.parent, meta, target_ref)
        if target_ref == "execute":
            check_execute_gate(task_md.parent, workspace, meta)
        if normalized_changes.get("status") == "done":
            problems = done_problems(task_md.parent, meta, task_md)
            if problems:
                raise StateError("done gate failed: " + "；".join(problems))
            meta.pop("invalidated_verify_sha256", None)
        meta["updated"] = date.today().isoformat()
        body = text[re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S).end():]
        if "criterion" in changes:
            section = f"## 完成判据\n{changes['criterion'] or '待明确；未明确前不得进入 execute。'}\n\n"
            body, count = re.subn(r"^## 完成判据\n.*?(?=^## |\Z)", section, body, flags=re.S | re.M)
            if not count:
                body = body.rstrip() + "\n\n" + section
        if next_action is not None:
            section = f"## 下一动作\n{next_action}\n\n"
            body, count = re.subn(r"^## 下一动作\n.*?(?=^## |\Z)", section, body, flags=re.S | re.M)
            if not count:
                body = body.rstrip() + "\n\n" + section
        reset = reset_confirmations(task_md.parent, meta, stale_reason) if stale_reason else []
        atomic_write(task_md, render(meta, body))
        rebuild_index(workspace)
    return task_md, reset


def is_root(meta: dict[str, str]) -> bool:
    return meta.get("parent", "null") in {"", "null", "None"}


def accepted_confirmations(meta: dict[str, str], *, inherited: bool = False) -> set[str]:
    """human 必须由用户确认；goal 与继承父意图的子任务可记 not-required。"""
    if inherited or meta.get("confirm_mode", "human") == "goal":
        return {"confirmed", "not-required"}
    return {"confirmed"}


def check_intent_gate(task_root: Path, meta: dict[str, str], target_ref: str) -> None:
    state = intent_confirm_state(task_root)
    accepted = accepted_confirmations(meta, inherited=not is_root(meta))
    if state not in accepted:
        raise StateError(
            f"{target_ref} requires context/current.md 意图确认状态 to be {' or '.join(sorted(accepted))} "
            f"(confirm_mode {meta.get('confirm_mode', 'human')}), got {state!r}"
        )


def check_execute_gate(task_root: Path, workspace: Path, meta: dict[str, str]) -> None:
    if meta.get("status") != "active":
        raise StateError(f"execute requires status active, got {meta.get('status')!r}")
    if meta.get("criterion", "").strip().lower() in {"", "null", "none"}:
        raise StateError("execute requires a non-empty criterion")
    check_approval_gate(task_root, workspace, meta)
    plan_state = plan_confirm_state(task_root)
    accepted = accepted_confirmations(meta)
    if plan_state not in accepted:
        raise StateError(
            f"execute requires PLAN.md 实施确认 to be {' or '.join(sorted(accepted))} "
            f"(confirm_mode {meta.get('confirm_mode', 'human')}), got {plan_state!r}"
        )
    problems = preflight_problems(task_root)
    if problems:
        raise StateError("execute requires a complete PLAN.md 开工前提: " + "；".join(problems))


def claim_task(workspace: Path, value: str, owner: str) -> Path:
    _, parent, _ = split_task_path(value)
    if parent is None:
        raise StateError("only child tasks can be claimed")
    if not valid_id(owner):
        raise StateError("worker id must be lowercase kebab-case")
    task_md = task_dir(workspace, value) / "TASK.md"
    if not task_md.is_file():
        raise StateError(f"task does not exist: {task_md}")
    with state_lock(workspace):
        meta, text = parse_task(task_md)
        if meta.get("status") != "active":
            raise StateError("claim requires an active child task")
        claimed_by = meta.get("claimed_by", "null")
        if claimed_by == owner:
            return task_md
        if claimed_by not in {"", "null", "None"}:
            raise StateError(f"task is already claimed by {claimed_by}")
        meta["claimed_by"] = owner
        meta["claimed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        meta["updated"] = date.today().isoformat()
        body = text[re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S).end():]
        atomic_write(task_md, render(meta, body))
        rebuild_index(workspace)
    return task_md


def release_task(workspace: Path, value: str, owner: str | None, force: bool) -> Path:
    _, parent, _ = split_task_path(value)
    if parent is None:
        raise StateError("only child tasks can be released")
    if not force and (owner is None or not valid_id(owner)):
        raise StateError("release requires a valid owner or --force")
    task_md = task_dir(workspace, value) / "TASK.md"
    if not task_md.is_file():
        raise StateError(f"task does not exist: {task_md}")
    with state_lock(workspace):
        meta, text = parse_task(task_md)
        claimed_by = meta.get("claimed_by", "null")
        if claimed_by in {"", "null", "None"}:
            return task_md
        if not force and claimed_by != owner:
            raise StateError(f"task is claimed by {claimed_by}, not {owner}")
        meta["claimed_by"] = "null"
        meta["claimed_at"] = "null"
        meta["updated"] = date.today().isoformat()
        body = text[re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S).end():]
        atomic_write(task_md, render(meta, body))
        rebuild_index(workspace)
    return task_md


def row_for(tasks_root: Path, path: Path, archived: bool) -> str:
    meta, _ = parse_task(path)
    relative = path.parent.relative_to(tasks_root).as_posix()
    title = path.read_text(encoding="utf-8").split("# ", 1)[1].split("\n", 1)[0] if "# " in path.read_text(encoding="utf-8") else meta.get("slug", "?")
    if archived:
        archived_day = meta.get("archived", "")
        if not archived_day and len(path.parent.parents) >= 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", path.parent.parent.name):
            archived_day = path.parent.parent.name
        archived_day = archived_day or meta.get("updated", "")
        return f"| {meta.get('slug', '?')} | {archived_day} | {title} | {meta.get('status', '')} | {relative} |"
    return f"| {meta.get('slug', '?')} | {title} | {meta.get('updated', '')} | {meta.get('status', '')} / {meta.get('current_ref', '')} | {relative} |"


def rebuild_index(workspace: Path) -> Path:
    root = workspace / "tasks"
    ongoing = sorted((root / "ongoing").glob("**/TASK.md")) if (root / "ongoing").is_dir() else []
    archived = sorted((root / "archive").glob("**/TASK.md")) if (root / "archive").is_dir() else []
    lines = [
        "# Tasks", "", "派生索引；由 `task_state.py rebuild-index` 重建，不手改状态。", "",
        "## Ongoing", "", "| 任务 | 标题 | 更新 | 状态 / 当前环节 | 路径 |", "|---|---|---|---|---|",
    ]
    lines += [row_for(root, path, False) for path in ongoing]
    lines += ["", "## Archived", "", "| 任务 | 归档日 | 标题 | 状态 | 路径 |", "|---|---|---|---|---|"]
    lines += [row_for(root, path, True) for path in archived]
    index = root / "INDEX.md"
    atomic_write(index, "\n".join(lines) + "\n")
    return index


NON_APPROVAL_DESIGN_DOCS = {"grill.md"}


def has_design_docs(task_root: Path) -> bool:
    design_dir = task_root / "design"
    if not design_dir.is_dir():
        return False
    return any(p.name not in NON_APPROVAL_DESIGN_DOCS for p in design_dir.glob("*.md"))


def _extract_label_value(text: str, match: re.Match[str]) -> str:
    val = (match.group(1) or "").strip()
    if val:
        return val
    return next((line.strip() for line in text[match.end():].splitlines() if line.strip()), "")


def _is_exact_approved(val: str) -> bool:
    cleaned = re.sub(r"^[*`_\s]+|[*`_\s]+$", "", val)
    match = EXACT_APPROVED.fullmatch(cleaned)
    if not match:
        return False
    note = match.group(1) or ""
    return not (note and DISQUALIFY_VERDICT.search(note))


def approval_granted(text: str, *, legacy_path: bool = False) -> bool:
    """精确状态判定：分离结论与状态/结果行，拒绝条件限定、否定与多行冲突结论。"""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    if any(not NOTE_LINE.match(ln) and STANDALONE_REJECT.match(ln) for ln in lines):
        return False
    verdicts = [_extract_label_value(text, m) for m in VERDICT_ONLY.finditer(text)]
    statuses = [_extract_label_value(text, m) for m in STATUS_RESULT.finditer(text)]
    if any(DISQUALIFY_VERDICT.search(v) for v in statuses):
        return False
    if verdicts:
        return all(_is_exact_approved(v) for v in verdicts)
    if statuses:
        return any(_is_exact_approved(v) for v in statuses)
    non_fp = [line for line in lines if not APPROVAL_FINGERPRINT_LINE.fullmatch(line)]
    body = [line for line in non_fp if not line.startswith("#")]
    if body:
        if _is_exact_approved(body[0]):
            return True
        if legacy_path and non_fp and LEGACY_APPROVED_HEADING.fullmatch(non_fp[0]) and not any(DISQUALIFY_VERDICT.search(ln) for ln in body):
            return True
        return False
    return len(non_fp) == 1 and bool(LEGACY_APPROVED_HEADING.fullmatch(non_fp[0]))


def _norm_text(text: str) -> str:
    return re.sub(r"\r\n?", "\n", text).rstrip()


def compute_approval_fingerprint(task_root: Path, criterion: str) -> dict:
    """确定性批准内容指纹：仅覆盖获批方案输入，排除步骤/勾选/基线噪声与 mtime。"""
    design_map: dict[str, str] = {}
    inputs: list[str] = ["criterion"]
    design_dir = task_root / "design"
    if design_dir.is_dir():
        for path in sorted(design_dir.glob("*.md"), key=lambda p: p.name):
            if path.name not in NON_APPROVAL_DESIGN_DOCS:
                design_map[path.name] = _norm_text(path.read_text(encoding="utf-8"))
                inputs.append(f"design/{path.name}")
    roadmap_path = task_root / "ROADMAP.md"
    roadmap_text = _norm_text(roadmap_path.read_text(encoding="utf-8")) if roadmap_path.is_file() else None
    if roadmap_text is not None:
        inputs.append("ROADMAP.md")
    plan_scope: dict[str, str] = {}
    if not design_map:
        fields = preflight_fields(task_root)
        for name in PLAN_APPROVAL_FIELDS:
            val = _norm_text(fields.get(name, ""))
            if val:
                plan_scope[name] = val
        if plan_scope:
            inputs.append(f"PLAN.md#开工前提({','.join(sorted(plan_scope))})")
    payload = {
        "criterion": _norm_text(criterion).strip(),
        "design": design_map,
        "roadmap": roadmap_text,
        "plan_scope": plan_scope,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return {"fingerprint": digest, "inputs": inputs}


def extract_approval_fingerprint(text: str) -> tuple[str | None, bool]:
    """返回 (fingerprint, conflict)。多处不同指纹视为冲突。"""
    found = [m.group(1).lower() for m in APPROVAL_FINGERPRINT_LINE.finditer(text)]
    if not found:
        return None, False
    unique = set(found)
    if len(unique) > 1:
        return None, True
    return found[0], False


def effective_approval_file(task_root: Path) -> tuple[Path | None, bool]:
    """reviews/APPROVED.md 存在即为唯一生效批准文件；仅缺失时回退旧 approve/APPROVED.md。"""
    canonical = task_root / "reviews" / "APPROVED.md"
    if canonical.is_file():
        return canonical, False
    legacy = task_root / "approve" / "APPROVED.md"
    if legacy.is_file():
        return legacy, True
    return None, False


def task_approval_status(task_root: Path, criterion: str | None = None) -> tuple[str, Path | None, bool, str]:
    path, legacy = effective_approval_file(task_root)
    if path is None:
        return "missing", None, False, ""
    text = path.read_text(encoding="utf-8")
    if not text.strip() or not approval_granted(text, legacy_path=legacy):
        return "invalid", path, legacy, "批准结论未通过或已标 stale"
    recorded, conflict = extract_approval_fingerprint(text)
    if conflict:
        return "stale_fingerprint", path, legacy, "APPROVED.md 存在多条冲突的批准指纹"
    if criterion is None:
        task_md = task_root / "TASK.md"
        criterion = parse_task(task_md)[0].get("criterion", "") if task_md.is_file() else ""
    expected = compute_approval_fingerprint(task_root, criterion)["fingerprint"]
    if recorded is None:
        if legacy:
            return "approved_legacy", path, True, "freshness-unverified: legacy approve/APPROVED.md 无批准指纹，新鲜度未验证"
        return "unstamped", path, False, "approval-unstamped"
    if recorded != expected:
        return "stale_fingerprint", path, legacy, f"批准指纹失配（记录 {recorded} != 当前 {expected}），方案或判据已变更须重新批准"
    return "approved", path, legacy, ""


def stamp_approval_digest(workspace: Path, value: str, stamp: bool) -> dict:
    task_md = task_dir(workspace, value) / "TASK.md"
    if not task_md.is_file():
        raise StateError(f"task does not exist: {task_md}")
    with state_lock(workspace):
        meta, _ = parse_task(task_md)
        info = compute_approval_fingerprint(task_md.parent, meta.get("criterion", ""))
        fp = info["fingerprint"]
        out = {
            "ok": True,
            "task": str(task_md),
            "fingerprint": fp,
            "inputs": info["inputs"],
            "stamped": False,
        }
        if not stamp:
            return out
        approved_path = task_md.parent / "reviews" / "APPROVED.md"
        if not approved_path.is_file():
            raise StateError(f"无法补印：缺少 {approved_path}")
        text = approved_path.read_text(encoding="utf-8")
        if not text.strip() or not approval_granted(text, legacy_path=False):
            raise StateError("无法补印：reviews/APPROVED.md 当前结论不是有效批准，请先完成 approve")
        recorded, conflict = extract_approval_fingerprint(text)
        if conflict:
            raise StateError("无法补印：reviews/APPROVED.md 存在多条冲突的批准指纹，请重入 approve")
        if recorded is not None and recorded != fp:
            raise StateError(
                f"无法补印：reviews/APPROVED.md 已有失配指纹（记录 {recorded} != 当前 {fp}），"
                "方案或判据已变更须重入 approve，不能直接覆盖旧指纹"
            )
        if recorded == fp:
            out["stamped"] = False
            out["file"] = "reviews/APPROVED.md"
            return out
        fp_line = f"- 批准指纹：{fp}"
        m = VERDICT_ONLY.search(text)
        if m:
            insert_at = text.find("\n", m.end())
            if insert_at == -1:
                new_text = text + "\n" + fp_line + "\n"
            else:
                new_text = text[:insert_at + 1] + fp_line + "\n" + text[insert_at + 1:]
        else:
            new_text = text.rstrip("\n") + "\n" + fp_line + "\n"
        atomic_write(approved_path, new_text)
        out["stamped"] = True
        out["file"] = "reviews/APPROVED.md"
        return out


def _approval_error_message(status: str, detail: str, task_path_hint: str, prefix: str = "") -> str:
    head = f"{prefix}" if prefix else ""
    if status == "unstamped":
        return (
            f"{head}approval-unstamped: reviews/APPROVED.md 缺「- 批准指纹：sha256:...」；"
            f"若确认原批准仍覆盖当前方案，运行 `task_state.py approval-digest <workspace> {task_path_hint} --stamp` 补印，否则重入 approve"
        )
    if status == "stale_fingerprint":
        return f"{head}reviews/APPROVED.md {detail}"
    return f"{head}execute requires an approving reviews/APPROVED.md（{detail or '缺失或未通过'}）"


def high_consequence(task_root: Path) -> bool:
    return preflight_fields(task_root).get("出错后果", "").startswith("高")


def task_requires_approval(task_root: Path) -> bool:
    return has_design_docs(task_root) or high_consequence(task_root) or effective_approval_file(task_root)[0] is not None


def normalize_criterion_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "").strip())


def roadmap_child_criterion(parent_root: Path, child_slug: str) -> tuple[bool, str | None]:
    roadmap = parent_root / "ROADMAP.md"
    if not roadmap.is_file():
        return False, None
    lines = roadmap.read_text(encoding="utf-8").splitlines()
    item_idx: int | None = None
    crit_idx: int | None = None
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|"):
            item_idx = crit_idx = None
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if item_idx is None:
            norm = [re.sub(r"[`*_\s]", "", c) for c in cells]
            if "项" in norm and "子判据" in norm:
                item_idx, crit_idx = norm.index("项"), norm.index("子判据")
            continue
        if all(re.fullmatch(r"[-:\s]+", c) for c in cells if c):
            continue
        if max(item_idx, crit_idx) < len(cells):
            slug_cell = re.sub(r"[`*_\s]", "", cells[item_idx])
            if slug_cell == child_slug:
                return True, normalize_criterion_text(cells[crit_idx])
    return True, None


def expected_parent_for_dir(task_root: Path, workspace: Path) -> str | None:
    ongoing = (workspace / "tasks" / "ongoing").resolve()
    try:
        rel = task_root.resolve().relative_to(ongoing).parts
    except ValueError:
        return None
    if len(rel) == 3 and rel[1] == "subtasks":
        return rel[0]
    return None


def parent_consistency_error(task_root: Path, workspace: Path, meta: dict[str, str]) -> str | None:
    expected = expected_parent_for_dir(task_root, workspace)
    raw = meta.get("parent", "null").strip()
    actual = None if raw in {"", "null", "None", "~"} else raw
    if actual is not None and not valid_id(actual):
        return f"TASK.md parent 字段非法：{actual!r}"
    if expected is None and actual is not None:
        return f"根任务 TASK.md 不得声明非空 parent（meta={actual!r}），禁止跨任务借用批准"
    if expected is not None and actual is not None and actual != expected:
        return f"子任务 TASK.md parent 与任务路径不一致（meta={actual!r}, path={expected!r}）"
    return None


def check_approval_gate(task_root: Path, workspace: Path, meta: dict[str, str]) -> None:
    parent_err = parent_consistency_error(task_root, workspace, meta)
    if parent_err:
        raise StateError(parent_err)
    valid_states = {"approved", "approved_legacy"}
    expected_parent = expected_parent_for_dir(task_root, workspace)
    if expected_parent is not None:
        parent = expected_parent
        parent_root = workspace / "tasks" / "ongoing" / parent
        p_status, _, _, p_detail = task_approval_status(parent_root)
        if task_requires_approval(parent_root) and p_status not in valid_states:
            raise StateError(_approval_error_message(p_status, p_detail, parent, prefix="父任务 "))
        child_hint = f"{parent}/subtasks/{meta.get('slug', task_root.name)}"
        c_status, c_path, _, c_detail = task_approval_status(task_root, meta.get("criterion", ""))
        if c_path is not None:
            if c_status not in valid_states:
                raise StateError(_approval_error_message(c_status, c_detail, child_hint))
            return
        if has_design_docs(task_root) or high_consequence(task_root):
            if p_status not in valid_states:
                reason = "出错后果为高" if high_consequence(task_root) else "design docs exist"
                raise StateError(f"execute requires an approving reviews/APPROVED.md ({reason}，not-required 不适用)")
            has_rm, rm_crit = roadmap_child_criterion(parent_root, meta.get("slug", task_root.name))
            if has_rm:
                child_crit = normalize_criterion_text(meta.get("criterion", ""))
                if rm_crit is None or rm_crit != child_crit:
                    raise StateError(
                        "子任务 criterion 未被父 ROADMAP.md 覆盖，须更新并重批父 ROADMAP 或落本任务 reviews/APPROVED.md"
                    )
        return

    slug = meta.get("slug", task_root.name)
    status, path, _, detail = task_approval_status(task_root, meta.get("criterion", ""))
    if path is not None and status not in valid_states:
        raise StateError(_approval_error_message(status, detail, slug))
    if has_design_docs(task_root) and status not in valid_states:
        raise StateError("execute requires an approving reviews/APPROVED.md when design docs exist（不可用 not-required 跳过）")
    if high_consequence(task_root) and status not in valid_states:
        raise StateError("execute requires an approving reviews/APPROVED.md（出错后果为高，not-required 不适用）")


def archive_task(workspace: Path, value: str, archive_date: str | None = None) -> Path:
    _, parent, slug = split_task_path(value)
    if parent is not None:
        raise StateError("archive operates on top-level task trees; close child tasks then archive parent")
    src_dir = workspace / "tasks" / "ongoing" / slug
    task_md = src_dir / "TASK.md"
    if not task_md.is_file():
        raise StateError(f"task does not exist: {task_md}")
    day = archive_date or date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise StateError(f"invalid archive date: {day}")
    with state_lock(workspace):
        meta, text = parse_task(task_md)
        abandoned = meta.get("status") == "archived"
        if not abandoned:
            problems = done_problems(src_dir, meta, task_md)
            if problems:
                raise StateError("archive gate failed: " + "；".join(problems))
            meta.pop("invalidated_verify_sha256", None)
        dst_dir = workspace / "tasks" / "archive" / day / slug
        if dst_dir.exists():
            raise StateError(f"archive destination already exists: {dst_dir}")
        meta["status"] = "archived" if abandoned else "done"
        meta["archived"] = day
        meta["updated"] = day
        body = text[re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S).end():]
        atomic_write(task_md, render(meta, body))
        dst_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_dir), str(dst_dir))
        rebuild_index(workspace)
    return dst_dir / "TASK.md"


def reopen_task(workspace: Path, value: str, reason: str, archive_date: str | None = None) -> tuple[Path, list[str]]:
    _, parent, slug = split_task_path(value)
    if parent is not None:
        raise StateError("reopen operates on archived top-level task trees")
    if not reason.strip():
        raise StateError("reopen requires a non-empty --reason")
    archive_root = workspace / "tasks" / "archive"
    if archive_date:
        candidates = [archive_root / archive_date / slug]
    else:
        candidates = sorted(archive_root.glob(f"*/{slug}"), reverse=True) if archive_root.is_dir() else []
    src_dir = next((c for c in candidates if (c / "TASK.md").is_file()), None)
    if src_dir is None:
        raise StateError(f"archived task not found: {slug}")
    dst_dir = workspace / "tasks" / "ongoing" / slug
    with state_lock(workspace):
        if dst_dir.exists():
            raise StateError(f"ongoing task already exists: {dst_dir}")
        task_md = src_dir / "TASK.md"
        meta, text = parse_task(task_md)
        today = date.today().isoformat()
        meta["status"] = "active"
        meta["current_ref"] = "intent"
        meta["reopened"] = today
        meta["reopen_reason"] = reason.strip()
        meta.pop("archived", None)
        meta["updated"] = today
        body = text[re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S).end():]
        reset = reset_confirmations(src_dir, meta, "任务已重开")
        atomic_write(task_md, render(meta, body))
        dst_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_dir), str(dst_dir))
        rebuild_index(workspace)
    return dst_dir / "TASK.md", reset


def summary_last_verify_section(summary_text: str) -> str | None:
    matches = list(SUMMARY_VERIFY_HEADING.finditer(summary_text))
    if not matches:
        return None
    start = matches[-1].end()
    nxt = re.search(r"^##\s+", summary_text[start:], re.M)
    end = start + nxt.start() if nxt else len(summary_text)
    return summary_text[start:end]


def summary_verify_digest(task_root: Path) -> str | None:
    summary_md = task_root / "SUMMARY.md"
    if not summary_md.is_file():
        return None
    text = summary_md.read_text(encoding="utf-8")
    sec = summary_last_verify_section(text)
    payload = re.sub(r"\r\n?", "\n", sec if sec is not None else text).strip()
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def valid_verify_line(line: str) -> bool:
    body = re.sub(r"^(?:[-*+>]|\d+[.)])\s*", "", line.strip()).strip()
    if not body or body.startswith("#"):
        return False
    for m in RATIO_FRACTION.finditer(body):
        passed, total = int(m.group(1)), int(m.group(2))
        if total == 0 or passed < total:
            return False
    cleaned = ZERO_COUNT_PHRASE.sub("", body)
    return not SUMMARY_UNRUN_OR_FAIL.search(cleaned) and bool(SUMMARY_ACTION.search(body)) and bool(SUMMARY_OUTCOME.search(body))


def summary_problems(task_root: Path, meta: dict[str, str] | None = None) -> list[str]:
    summary_md = task_root / "SUMMARY.md"
    if not summary_md.is_file():
        return ["done requires SUMMARY.md with「## 结果与验证」与实测验证记录"]
    text = summary_md.read_text(encoding="utf-8")
    sec = summary_last_verify_section(text)
    if sec is None:
        return ["SUMMARY.md 缺「## 结果与验证」节"]
    lines = [ln.strip() for ln in sec.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not any(valid_verify_line(ln) for ln in lines):
        return ["SUMMARY.md「结果与验证」须至少包含一条验证方式与实测通过结果（未运行、失败或空话不放行）"]
    if meta:
        inv = meta.get("invalidated_verify_sha256", "")
        if inv and inv not in {"null", "None"} and summary_verify_digest(task_root) == inv:
            return ["SUMMARY.md 仍为判据变更/重开前的旧验证，须追加本轮新验证记录"]
    return []


def has_valid_summary(task_root: Path, meta: dict[str, str] | None = None) -> bool:
    return not summary_problems(task_root, meta)


def intent_confirm_state(task_root: Path) -> str:
    current_md = task_root / "context" / "current.md"
    if not current_md.is_file():
        return "missing"
    text = current_md.read_text(encoding="utf-8")
    match = re.search(r"^##\s+意图\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    scope = match.group(1) if match else text
    status = re.search(r"^\s*[-*]?\s*确认状态\s*[:：]\s*([A-Za-z0-9_-]+)", scope, re.M)
    return status.group(1).strip() if status else "missing"


def plan_confirm_state(task_root: Path) -> str:
    plan_md = task_root / "PLAN.md"
    if not plan_md.is_file():
        return "missing"
    text = plan_md.read_text(encoding="utf-8")
    match = re.search(r"^##\s+实施确认\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    if not match:
        return "missing"
    status = re.search(r"^\s*[-*]?\s*状态\s*[:：]\s*([A-Za-z0-9_-]+)", match.group(1), re.M)
    return status.group(1).strip() if status else "pending"


def _invalidate_approval_file(task_root: Path, reason: str) -> str | None:
    path, legacy = effective_approval_file(task_root)
    if path is None:
        return None
    text = path.read_text(encoding="utf-8")
    if not text.strip() or not approval_granted(text, legacy_path=legacy):
        return None
    stale_line = f"- 结论：stale（{reason}，须重新批准）"
    if VERDICT_ONLY.search(text):
        new_text = VERDICT_ONLY.sub(stale_line, text)
    else:
        new_text = stale_line + "\n" + text
    atomic_write(path, new_text)
    return path.relative_to(task_root).as_posix()


def reset_confirmations(task_root: Path, meta: dict[str, str], reason: str) -> list[str]:
    """把已有确认改回 pending，已有批准标 stale，并记录旧 SUMMARY 指纹（不改写 SUMMARY.md）。"""
    targets = [("PLAN.md", "实施确认", "状态")]
    if is_root(meta):
        targets.insert(0, ("context/current.md", "意图", "确认状态"))
    reset: list[str] = []
    for name, title, label in targets:
        path = task_root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        section = re.search(rf"^##\s+{title}\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
        if not section:
            continue
        body, count = re.subn(
            rf"^(\s*[-*]?\s*{label}\s*[:：]\s*)(?!pending)\S.*$", rf"\g<1>pending（{reason}，须重新确认）", section.group(1), count=1, flags=re.M
        )
        if count:
            atomic_write(path, text[:section.start(1)] + body + text[section.end(1):])
            reset.append(name)
    stale_approval = _invalidate_approval_file(task_root, reason)
    if stale_approval:
        reset.append(stale_approval)
    old_digest = summary_verify_digest(task_root)
    if old_digest:
        meta["invalidated_verify_sha256"] = old_digest
    return reset


def preflight_fields(task_root: Path) -> dict[str, str]:
    plan_md = task_root / "PLAN.md"
    text = plan_md.read_text(encoding="utf-8") if plan_md.is_file() else ""
    section = re.search(r"^##\s+开工前提\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    if not section:
        return {}
    body = section.group(1)
    labels = list(PREFLIGHT_LABEL.finditer(body))
    ends = [item.start() for item in labels[1:]] + [len(body)]
    return {item.group(1): body[item.end():end].strip().lstrip("-* ") for item, end in zip(labels, ends)}


def parse_open_questions(task_root: Path) -> tuple[list[str], list[str]]:
    current_md = task_root / "context" / "current.md"
    text = current_md.read_text(encoding="utf-8") if current_md.is_file() else ""
    section = re.search(r"^##\s+未决问题\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    if not section:
        return [], []
    ids: list[str] = []
    errors: list[str] = []
    for raw in section.group(1).splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.fullmatch(r"[-:\s]+", c) for c in cells if c):
                continue
            if cells and re.sub(r"[`*_\s]", "", cells[0]).lower() in {"id", "编号"}:
                continue
            m = re.match(r"^\|\s*[`*]*?(U-\d+)[`*]*?\s*\|", line)
            if m:
                ids.append(m.group(1))
                continue
        else:
            m = re.match(r"^(?:[-*+]|\d+[.)])\s+[`*]*?(U-\d+)\b", line)
            if m:
                ids.append(m.group(1))
                continue
        if re.search(r"\bU-\d+\b", line):
            errors.append(f"context/current.md「未决问题」含未按表/列表格式记录的项：{line[:40]}")
    return ids, errors


def open_questions(task_root: Path) -> list[str]:
    ids, _ = parse_open_questions(task_root)
    return ids


def carried_with_reason(carried: str, question: str) -> bool:
    match = re.search(rf"\b{question}\b(.*?)(?=\bU-\d+\b|\Z)", carried, re.S)
    if not match:
        return False
    reason = re.sub(r"^[\s:：—\-、，,]+|[\s:：—\-、，,]+$", "", match.group(1))
    if not reason or UNFILLED.search(reason) or CARRIED_EXCUSE.fullmatch(reason):
        return False
    words = re.findall(r"[A-Za-z0-9_]+", reason)
    cjk = re.findall(r"[\u4e00-\u9fff]", reason)
    return len(words) >= 2 or len(cjk) >= 4 or len(re.sub(r"\W+", "", reason)) >= 8


def _clean_cell(value: str) -> str:
    return re.sub(r"^[`*_\s]+|[`*_\s]+$", "", value)


def _has_real_evidence(value: str) -> bool:
    cleaned = _clean_cell(value)
    return bool(cleaned) and cleaned not in {"-", "—", "无", "none", "n/a", "na"} and not UNFILLED.search(cleaned)


def unresolved_review_findings(task_root: Path, confirm_mode: str) -> list[str]:
    reviews_dir = task_root / "reviews"
    if not reviews_dir.is_dir():
        return []
    dispositions: dict[str, tuple[str, str, str, str]] = {}
    unstructured: list[tuple[str, str]] = []
    for path in sorted(reviews_dir.glob("*.md")):
        if path.name == "APPROVED.md":
            continue
        text = path.read_text(encoding="utf-8")
        # Parse authoritative ## 处置记录 / ## Findings tables by header columns
        for sec in re.finditer(r"^##\s+(?:处置记录|Findings)\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M | re.I):
            id_idx = sev_idx = st_idx = ev_idx = None
            for raw in sec.group(1).splitlines():
                line = raw.strip()
                if not line.startswith("|"):
                    id_idx = sev_idx = st_idx = ev_idx = None
                    continue
                cells = [c.strip() for c in line.strip("|").split("|")]
                if id_idx is None:
                    norm = [_clean_cell(c).lower() for c in cells]
                    for i, name in enumerate(norm):
                        if name in {"id", "编号"}:
                            id_idx = i
                        elif name in {"级别", "严重度", "severity"}:
                            sev_idx = i
                        elif name in {"状态", "处置", "status"}:
                            st_idx = i
                        elif name in {"依据", "验证", "说明", "evidence"}:
                            ev_idx = i
                    continue
                if all(re.fullmatch(r"[-:\s]+", c) for c in cells if c):
                    continue
                if id_idx is not None and sev_idx is not None and st_idx is not None and max(id_idx, sev_idx, st_idx) < len(cells):
                    rf_id = _clean_cell(cells[id_idx])
                    sev = _clean_cell(cells[sev_idx])
                    st = _clean_cell(cells[st_idx]).lower()
                    ev = _clean_cell(cells[ev_idx]) if (ev_idx is not None and ev_idx < len(cells)) else ""
                    if re.fullmatch(r"RF-\d+", rf_id) and HIGH_SEVERITY.fullmatch(sev):
                        dispositions[rf_id] = (sev, st, ev, path.name)
        # Collect high-severity RF-n mentioned anywhere outside tables for fail-closed check
        for raw in text.splitlines():
            if HIGH_SEVERITY_INLINE.search(raw):
                for rf_id in re.findall(r"\bRF-\d+\b", raw):
                    unstructured.append((rf_id, path.name))

    problems: list[str] = []
    for rf_id, (sev, st, ev, fname) in sorted(dispositions.items()):
        if st == "fixed":
            if not _has_real_evidence(ev):
                problems.append(f"{fname} 中 {rf_id}（{sev}）标为 fixed 但缺重验证据")
        elif st == "accepted-recorded":
            if confirm_mode == "goal":
                problems.append(f"goal 模式不放行 accepted-recorded 的 {rf_id}（{sev}）")
            elif not _has_real_evidence(ev):
                problems.append(f"{fname} 中 {rf_id}（{sev}）标为 accepted-recorded 但缺用户接受依据")
        else:
            problems.append(f"{fname} 中 {rf_id}（{sev}）当前状态为 {st or '空'}，须处置为 fixed 并重验")

    seen_missing: set[str] = set()
    for rf_id, fname in unstructured:
        if rf_id not in dispositions and rf_id not in seen_missing:
            seen_missing.add(rf_id)
            problems.append(f"reviews/{fname} 含未进入「## 处置记录」表的 Blocker/Major {rf_id}，须补齐处置表")
    return problems


def done_problems(task_root: Path, meta: dict[str, str], task_md: Path) -> list[str]:
    problems = summary_problems(task_root, meta)
    children = child_tasks(task_md)
    if any(parse_task(path)[0].get("status") != "done" for path in children):
        problems.append("done parent requires every child task to be done")
    q_ids, q_errs = parse_open_questions(task_root)
    problems.extend(q_errs)
    if q_ids:
        problems.append(
            f"未决问题 {'、'.join(q_ids)} 仍在 context/current.md（须解决并移出；不影响判据项请移入 SUMMARY 剩余风险并从当前表移除）"
        )
    problems.extend(unresolved_review_findings(task_root, meta.get("confirm_mode", "human")))
    return problems


def preflight_problems(task_root: Path) -> list[str]:
    plan_text = (task_root / "PLAN.md").read_text(encoding="utf-8")
    fields = preflight_fields(task_root)
    problems: list[str] = []
    if any(step in plan_text for step in PLACEHOLDER_STEPS):
        problems.append("仍有占位步骤，写明实际动作与验证")
    missing = [name for name in PREFLIGHT_FIELDS if not fields.get(name) or UNFILLED.search(fields[name])]
    if missing:
        problems.append(f"缺 {'、'.join(missing)}（写法见 references/plan.md）")
    if UNPROVEN.search(fields.get("关键前提", "")):
        problems.append("关键前提含未核实项，先做最小实验并写出处")
    consequence = fields.get("出错后果", "")
    if "出错后果" not in missing and not consequence.startswith(("低", "高")):
        problems.append("出错后果须以「低」或「高」开头")
    q_ids, q_errs = parse_open_questions(task_root)
    problems.extend(q_errs)
    unresolved = [item for item in q_ids if not carried_with_reason(fields.get(CARRIED_FIELD, ""), item)]
    if unresolved:
        problems.append(f"未决问题 {'、'.join(unresolved)} 须先解决并移出，或在「{CARRIED_FIELD}」写明为何不阻塞")
    return problems


def child_tasks(path: Path) -> list[Path]:
    root = path.parent / "subtasks"
    return sorted(root.glob("*/TASK.md")) if root.is_dir() else []


def reconcile(workspace: Path, value: str, repair: bool) -> dict:
    task_md = task_dir(workspace, value) / "TASK.md"
    meta, _ = parse_task(task_md)
    children = child_tasks(task_md)
    child_states = {path.parent.name: parse_task(path)[0].get("status") for path in children}
    errors: list[str] = []
    warnings: list[str] = []
    recommendation: str | None = None

    parent_err = parent_consistency_error(task_md.parent, workspace, meta)
    if parent_err:
        errors.append(parent_err)

    if task_md.stat().st_size > TASK_SOFT_BUDGET:
        warnings.append(f"TASK.md ({task_md.stat().st_size} B) 超过 {TASK_SOFT_BUDGET} B 软预算，建议下沉冷历史")
    ctx_md = task_md.parent / "context" / "current.md"
    if ctx_md.is_file() and ctx_md.stat().st_size > CONTEXT_SOFT_BUDGET:
        warnings.append(f"context/current.md ({ctx_md.stat().st_size} B) 超过 {CONTEXT_SOFT_BUDGET} B 软预算，建议压缩下沉")

    if meta.get("status") == "done":
        errors.extend(done_problems(task_md.parent, meta, task_md))
        if errors:
            recommendation = "close"

    if meta.get("status") == "active" and meta.get("current_ref") == "execute":
        status, _, _, detail = task_approval_status(task_md.parent, meta.get("criterion", ""))
        if status in {"invalid", "stale_fingerprint"}:
            errors.append(f"当前 execute 任务的批准文件已失效（{detail}），须重入 approve")
            recommendation = recommendation or "approve"
        elif status == "unstamped":
            warnings.append(
                f"approval-unstamped: 当前在途 execute 任务的 reviews/APPROVED.md 缺批准指纹；"
                f"若确认原批准仍覆盖当前方案，运行 `task_state.py approval-digest <workspace> {value} --stamp` 补印"
            )
        elif status == "approved_legacy":
            warnings.append(detail)
        expected_parent = expected_parent_for_dir(task_md.parent, workspace)
        if expected_parent is not None:
            parent_root = workspace / "tasks" / "ongoing" / expected_parent
            p_status, _, _, p_detail = task_approval_status(parent_root)
            if task_requires_approval(parent_root):
                if p_status in {"missing", "invalid", "stale_fingerprint"}:
                    errors.append(f"当前 execute 子任务的父任务批准已失效或缺失（{p_detail or '缺失'}），须重入父 approve")
                    recommendation = recommendation or "approve"
                elif p_status == "unstamped":
                    warnings.append(
                        f"approval-unstamped: 父任务 {expected_parent} 的 reviews/APPROVED.md 缺批准指纹，建议运行 approval-digest --stamp 补印"
                    )
                elif p_status == "approved_legacy":
                    warnings.append(f"父任务 {p_detail}")
        if plan_confirm_state(task_md.parent) == "pending":
            errors.append("当前 execute 任务的 PLAN.md 实施确认已回到 pending，须重入 plan 重新确认")
            recommendation = recommendation or "plan"

    if (
        not errors
        and children
        and all(state == "done" for state in child_states.values())
        and meta.get("status") == "active"
        and meta.get("current_ref") in {"decompose", "execute", "null"}
    ):
        recommendation = "verify"

    result = {
        "ok": not errors,
        "task": str(task_md),
        "status": meta.get("status"),
        "current_ref": meta.get("current_ref"),
        "claimed_by": meta.get("claimed_by", "null"),
        "claimed_at": meta.get("claimed_at", "null"),
        "children": child_states,
        "recommended_ref": recommendation,
        "errors": errors,
        "warnings": warnings,
        "repaired": False,
    }
    if repair and recommendation:
        changes = {"current_ref": recommendation}
        if errors and meta.get("status") == "done":
            changes["status"] = "active"
        next_msg = "按恢复校核重新路由。" if errors else None
        update_task(workspace, value, changes, next_msg)
        result["repaired"] = True
        result["ok"] = True
    return result



def worktree_key_for(task_path: str) -> str:
    _, parent, slug = split_task_path(task_path)
    return f"{parent}--{slug}" if parent else slug


def extract_next_action(text: str) -> str:
    match = re.search(r"^##\s+下一动作\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        cleaned = line.strip().lstrip("-* ").strip()
        if cleaned:
            return cleaned
    return ""


def read_worktree_branches(workspace: Path, task_path: str) -> list[dict[str, str]]:
    reg_path = workspace / "worktrees" / worktree_key_for(task_path) / "registry.json"
    if not reg_path.is_file():
        return []
    try:
        data = json.loads(reg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    repos = data.get("repos")
    if not isinstance(repos, dict):
        return []
    out: list[dict[str, str]] = []
    for repo_id, entry in sorted(repos.items()):
        if isinstance(entry, dict):
            out.append(
                {
                    "repo_id": str(repo_id),
                    "branch": str(entry.get("branch", "")),
                    "worktree": str(entry.get("worktree", "")),
                }
            )
    return out


def summarize_tasks(workspace: Path) -> dict:
    ongoing_root = workspace / "tasks" / "ongoing"
    task_files = sorted(ongoing_root.glob("**/TASK.md")) if ongoing_root.is_dir() else []
    tasks: list[dict] = []
    needs_decision: list[dict] = []
    ready_to_merge: list[dict] = []
    status_counts = {"active": 0, "blocked": 0, "pending": 0, "done": 0}

    for task_md in task_files:
        task_root = task_md.parent
        task_path = task_root.relative_to(ongoing_root).as_posix()
        meta, text = parse_task(task_md)
        status = meta.get("status", "unknown")
        if status in status_counts:
            status_counts[status] += 1
        current_ref = meta.get("current_ref", "null")
        title = text.split("# ", 1)[1].split("\n", 1)[0].strip() if "# " in text else meta.get("slug", task_path)
        branches = read_worktree_branches(workspace, task_path)
        reasons: list[str] = []
        if status == "blocked":
            reasons.append("blocked")
        if current_ref == "approve":
            reasons.append("awaiting-approval")
        if status == "active" and current_ref == "intent" and intent_confirm_state(task_root) == "pending":
            reasons.append("intent-pending")
        if status == "active" and current_ref in {"plan", "execute"} and plan_confirm_state(task_root) == "pending":
            reasons.append("plan-pending")
        is_ready_merge = (
            status == "active"
            and current_ref == "close"
            and has_valid_summary(task_root, meta)
            and bool(branches)
        )
        entry = {
            "task_path": task_path,
            "title": title,
            "status": status,
            "current_ref": current_ref,
            "confirm_mode": meta.get("confirm_mode", "human"),
            "claimed_by": meta.get("claimed_by", "null"),
            "branches": [item["branch"] for item in branches if item["branch"]],
            "next_action": extract_next_action(text),
            "decision_reasons": reasons,
            "ready_to_merge": is_ready_merge,
        }
        tasks.append(entry)
        if reasons:
            needs_decision.append(
                {
                    "task_path": task_path,
                    "title": title,
                    "reasons": reasons,
                    "next_action": entry["next_action"],
                }
            )
        if is_ready_merge:
            ready_to_merge.append(
                {
                    "task_path": task_path,
                    "title": title,
                    "branches": entry["branches"],
                    "repos": branches,
                }
            )

    return {
        "ok": True,
        "workspace": str(workspace),
        "counts": {
            "total": len(tasks),
            **status_counts,
            "needs_decision": len(needs_decision),
            "ready_to_merge": len(ready_to_merge),
        },
        "needs_decision": needs_decision,
        "ready_to_merge": ready_to_merge,
        "tasks": tasks,
    }


def format_summary(report: dict) -> str:
    counts = report["counts"]
    lines = [
        f"任务总览：共 {counts['total']} 项（active {counts['active']} / blocked {counts['blocked']} / pending {counts['pending']} / done {counts['done']}），待拍板 {counts['needs_decision']}，待合入 {counts['ready_to_merge']}。"
    ]
    if report["needs_decision"]:
        lines.append("")
        lines.append("待拍板：")
        for item in report["needs_decision"]:
            reason_str = ", ".join(item["reasons"])
            suffix = f" —— {item['next_action']}" if item["next_action"] else ""
            lines.append(f"- {item['task_path']} [{reason_str}]{suffix}")
    if report["ready_to_merge"]:
        lines.append("")
        lines.append("待合入：")
        for item in report["ready_to_merge"]:
            branch_str = ", ".join(item["branches"])
            lines.append(f"- {item['task_path']} ({branch_str})")
    if report["tasks"]:
        lines.append("")
        lines.append("进行中任务：")
        for item in report["tasks"]:
            owner = f" @{item['claimed_by']}" if item["claimed_by"] not in {"", "null", "None"} else ""
            lines.append(
                f"- {item['task_path']} | {item['status']}/{item['current_ref']} ({item['confirm_mode']}{owner})"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("workspace")
    init.add_argument("task_id")
    init.add_argument("--title", required=True)
    init.add_argument("--criterion", default="")
    init.add_argument("--parent")
    init.add_argument("--confirm-mode", choices=sorted(CONFIRM_MODES))
    update = sub.add_parser("update")
    update.add_argument("workspace")
    update.add_argument("task_path")
    update.add_argument("--status")
    update.add_argument("--current-ref")
    update.add_argument("--confirm-mode")
    update.add_argument("--execution")
    update.add_argument("--driver")
    update.add_argument("--criterion")
    update.add_argument("--next")
    claim = sub.add_parser("claim")
    claim.add_argument("workspace")
    claim.add_argument("task_path")
    claim.add_argument("--owner", required=True)
    release = sub.add_parser("release")
    release.add_argument("workspace")
    release.add_argument("task_path")
    release.add_argument("--owner")
    release.add_argument("--force", action="store_true")
    arch = sub.add_parser("archive")
    arch.add_argument("workspace")
    arch.add_argument("task_path")
    arch.add_argument("--date", default=None)
    reop = sub.add_parser("reopen")
    reop.add_argument("workspace")
    reop.add_argument("task_path")
    reop.add_argument("--reason", required=True)
    reop.add_argument("--archive-date", default=None)
    rebuild = sub.add_parser("rebuild-index")
    rebuild.add_argument("workspace")
    rec = sub.add_parser("reconcile")
    rec.add_argument("workspace")
    rec.add_argument("task_path")
    rec.add_argument("--repair", action="store_true")
    rec.add_argument("--json", action="store_true")
    adig = sub.add_parser("approval-digest")
    adig.add_argument("workspace")
    adig.add_argument("task_path")
    adig.add_argument("--stamp", action="store_true")
    summ = sub.add_parser("summary")
    summ.add_argument("workspace")
    summ.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        workspace = Path(args.workspace).expanduser().resolve()
        if args.command == "init":
            result = {"ok": True, "task": str(init_task(workspace, args.task_id, args.title, args.criterion, args.parent, args.confirm_mode))}
        elif args.command == "update":
            keys = ("status", "current-ref", "confirm-mode", "execution", "driver", "criterion")
            changes = {key.replace("-", "_"): value for key in keys if (value := getattr(args, key.replace("-", "_"))) is not None}
            updated, reset = update_task(workspace, args.task_path, changes, args.next)
            result = {"ok": True, "task": str(updated), "confirmations_reset": reset}
        elif args.command == "claim":
            claimed = claim_task(workspace, args.task_path, args.owner)
            result = {"ok": True, "task": str(claimed), "claimed_by": args.owner}
        elif args.command == "release":
            released = release_task(workspace, args.task_path, args.owner, args.force)
            result = {"ok": True, "task": str(released), "claimed_by": "null"}
        elif args.command == "archive":
            archived_md = archive_task(workspace, args.task_path, args.date)
            result = {"ok": True, "task": str(archived_md)}
        elif args.command == "reopen":
            reopened_md, reset = reopen_task(workspace, args.task_path, args.reason, args.archive_date)
            result = {"ok": True, "task": str(reopened_md), "confirmations_reset": reset}
        elif args.command == "rebuild-index":
            with state_lock(workspace):
                result = {"ok": True, "index": str(rebuild_index(workspace))}
        elif args.command == "approval-digest":
            result = stamp_approval_digest(workspace, args.task_path, args.stamp)
        elif args.command == "summary":
            result = summarize_tasks(workspace)
        else:
            result = reconcile(workspace, args.task_path, args.repair)
    except (StateError, OSError, json.JSONDecodeError) as exc:
        result = {"ok": False, "error": str(exc)}
        code = 1
    else:
        code = 0 if result.get("ok") else 1
    if args.command == "summary" and code == 0 and not getattr(args, "json", False):
        print(format_summary(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
