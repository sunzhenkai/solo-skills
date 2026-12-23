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
  task_state.py summary <workspace> [--json]

<task-path> is a task id or <parent-id>/subtasks/<child-id>, relative to tasks/ongoing/.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import date, datetime, timezone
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
UNPROVEN = re.compile(r"(?<!无)(?<!没有)[待未](?:核实|验证|实测)")
# 与 taskflow/scripts/check_handoff.py 的同名规则保持一致：skill 各自独立安装，不互相 import。
VERDICT_LABEL = re.compile(r"^[#\s>*-]*(?:审批|批准|评审)?(?:结论|状态|结果)\**[ \t]*(?:[:：]\**[ \t]*(.*))?$", re.M)
NOT_APPROVED = re.compile(r"驳回|拒绝|不同意|[未不待](?:获)?(?:批准|放行|通过|确认|审批)|reject|not\s+approved|pending", re.I)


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
        item = re.match(r"^([a-z_-]+):\s*(.*)$", line)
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
        if target_ref in {"plan", "execute"}:
            if stale_reason and (target_ref == "execute" or is_root(meta)):
                raise StateError(
                    f"{stale_reason}: apply this change without --current-ref {target_ref} (criterion or status first), "
                    "confirm the intent and plan again, then switch"
                )
            check_intent_gate(task_md.parent, meta, target_ref)
        if target_ref == "execute":
            check_execute_gate(task_md.parent, workspace, meta)
        if normalized_changes.get("status") == "done":
            if not has_valid_summary(task_md.parent):
                raise StateError("done requires non-empty SUMMARY.md with verification and knowledge closure")
            children = child_tasks(task_md)
            if any(parse_task(path)[0].get("status") != "done" for path in children):
                raise StateError("done parent requires every child task to be done")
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
    parent = None if is_root(meta) else meta["parent"]
    if has_design_docs(task_root) and not has_approval(task_root, workspace, parent):
        raise StateError("execute requires an approving reviews/APPROVED.md when design docs exist")
    if parent:
        parent_root = workspace / "tasks" / "ongoing" / parent
        if has_design_docs(parent_root) and not has_approval(parent_root, workspace, None):
            raise StateError("execute requires an approving 父任务 reviews/APPROVED.md because the parent has design docs")
    plan_state = plan_confirm_state(task_root)
    accepted = accepted_confirmations(meta)
    if plan_state not in accepted:
        raise StateError(
            f"execute requires PLAN.md 实施确认 to be {' or '.join(sorted(accepted))} "
            f"(confirm_mode {meta.get('confirm_mode', 'human')}), got {plan_state!r}"
        )
    problems = preflight_problems(task_root)
    if preflight_fields(task_root).get("出错后果", "").startswith("高") and not has_approval_file(task_root, workspace, parent):
        problems.append("出错后果为高，须先经 approve 落 reviews/APPROVED.md（not-required 不适用）")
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


def approval_not_required(task_root: Path) -> bool:
    for fname in ("TASK.md", "PLAN.md"):
        fpath = task_root / fname
        if not fpath.is_file():
            continue
        text = fpath.read_text(encoding="utf-8")
        m = re.search(r"(?m)^-\s*批准\s*[：:]\s*not-required\s*[：:]\s*(.+)$", text)
        if m and m.group(1).strip():
            return True
    return False


def approval_granted(text: str) -> bool:
    """有结论行就看结论首句，否则看首个正文行；明确驳回或待定的不算批准。"""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    label = VERDICT_LABEL.search(text)
    if label:
        verdict = (label.group(1) or "").strip() or next((line.strip() for line in text[label.end():].splitlines() if line.strip()), "")
    else:
        verdict = next((line for line in lines if not line.startswith("#")), lines[0])
    return not NOT_APPROVED.search(re.split(r"[，,。；;（(]", verdict, maxsplit=1)[0])


def has_approval_file(task_root: Path, workspace: Path, parent: str | None) -> bool:
    roots = [task_root]
    if parent and parent not in {"", "null", "None"}:
        roots.append(workspace / "tasks" / "ongoing" / parent)
    for path in (root / folder / "APPROVED.md" for root in roots for folder in ("reviews", "approve")):
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        if text.strip():
            return approval_granted(text)
    return False


def has_approval(task_root: Path, workspace: Path, parent: str | None) -> bool:
    return approval_not_required(task_root) or has_approval_file(task_root, workspace, parent)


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
            if not has_valid_summary(src_dir):
                raise StateError("archive requires non-empty SUMMARY.md with verification and knowledge closure")
            if any(parse_task(path)[0].get("status") != "done" for path in child_tasks(task_md)):
                raise StateError("archive requires every child task to be done")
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


def has_valid_summary(task_root: Path) -> bool:
    summary_md = task_root / "SUMMARY.md"
    if not summary_md.is_file():
        return False
    for raw in summary_md.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cleaned = re.sub(r"^[-*>\s]+", "", line).strip()
        if cleaned and cleaned.lower() not in PLACEHOLDER_SUMMARIES:
            return True
    return False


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


def reset_confirmations(task_root: Path, meta: dict[str, str], reason: str) -> list[str]:
    """把已有确认改回 pending；子任务的意图继承自父任务，只重置它的 PLAN。"""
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


def open_questions(task_root: Path) -> list[str]:
    current_md = task_root / "context" / "current.md"
    text = current_md.read_text(encoding="utf-8") if current_md.is_file() else ""
    section = re.search(r"^##\s+未决问题\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    return re.findall(r"^\s*[|*-]\s*\**(U-\d+)\b", section.group(1), re.M) if section else []


def carried_with_reason(carried: str, question: str) -> bool:
    match = re.search(rf"\b{question}\b(.*?)(?=\bU-\d+\b|\Z)", carried, re.S)
    return bool(match and re.search(r"\w{2,}", match.group(1)))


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
    unresolved = [item for item in open_questions(task_root) if not carried_with_reason(fields.get(CARRIED_FIELD, ""), item)]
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
    recommendation: str | None = None
    if children and all(state == "done" for state in child_states.values()) and meta.get("status") not in {"done", "archived"}:
        recommendation = "verify"
    if meta.get("status") == "done":
        if not has_valid_summary(task_md.parent):
            errors.append("done requires SUMMARY.md")
        if any(state != "done" for state in child_states.values()):
            errors.append("done parent requires every child task to be done")
        if errors:
            recommendation = "close"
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
        "repaired": False,
    }
    if repair and recommendation:
        changes = {"current_ref": recommendation}
        if errors:
            changes["status"] = "active"
        update_task(workspace, value, changes, "按恢复校核重新路由。")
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
            and has_valid_summary(task_root)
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
