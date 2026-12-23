#!/usr/bin/env python3
"""OpenSpec-only handoff gate; direct execution never uses this script.

Usage: check_handoff.py <workspace-root> <task-path> [--json]
New tasks require status=active, execution=openspec and an execute/review/verify/close
current_ref. Legacy handed-off/phase tasks remain readable for migration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ALLOWED_PHASES = ("propose", "apply", "archive", "done")
ALLOWED_REFS = ("execute", "review", "verify", "close")
SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
# 与 taskrail/scripts/task_state.py 的同名规则保持一致：skill 各自独立安装，不互相 import。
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
PREFLIGHT_FIELDS = ("验收对照", "关键前提", "基线", "出错后果")
CARRIED_FIELD = "带入未决"
PREFLIGHT_LABEL = re.compile(
    rf"^\s*[-*]?\s*\**({'|'.join((*PREFLIGHT_FIELDS, CARRIED_FIELD))})\**\s*(?:[（(][^）)\n]*[）)])?\s*[:：]\**", re.M
)
PLAN_APPROVAL_FIELDS = ("验收对照", "出错后果")
BYPASS_TOKEN = re.compile(r"^(?:\d{4}-\d{2}-\d{2}\s+)?user-confirmed\s*[:：]\s*(\S.{3,})$")
NON_APPROVAL_DESIGN_DOCS = {"grill.md"}
REDIRECT = "拒绝建 driver：回 taskrail 补齐 OpenSpec handoff；approve 只在路由要求时执行。"


def valid_task_path(value: str) -> bool:
    parts = value.split("/")
    return ((len(parts) == 1 and SAFE_ID.fullmatch(parts[0]) is not None) or
            (len(parts) == 3 and parts[1] == "subtasks" and
             SAFE_ID.fullmatch(parts[0]) is not None and SAFE_ID.fullmatch(parts[2]) is not None))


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


def parse_meta_with_source(text: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if match:
        block, source = match.group(1), "frontmatter"
    else:
        match = re.search(r"```ya?ml\s*\n(.*?)\n```", text, re.S)
        if match:
            block, source = match.group(1), "yaml_block"
        else:
            # 仅解析首个二级标题前的头部元信息，避免正文段落（如 ## 备注）伪装元数据或 gate_bypass
            heading = re.search(r"^##\s+", text, re.M)
            block, source = (text[:heading.start()] if heading else text), "header"
    meta: dict[str, str] = {}
    for line in block.splitlines():
        item = re.match(r"^[-*]?\s*([a-z0-9_-]+)\s*:\s*(.*?)\s*$", line)
        if item and item.group(1) not in meta:
            meta[item.group(1)] = unquote_scalar(item.group(2))
    return meta, source


def parse_meta(text: str) -> dict[str, str]:
    meta, _ = parse_meta_with_source(text)
    return meta


def section(text: str, title: str) -> str | None:
    match = re.search(rf"^##\s+{re.escape(title)}\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    return match.group(1) if match else None


def field(body: str, name: str) -> str | None:
    match = re.search(rf"^\s*[-*]?\s*{re.escape(name)}\s*[:：]\s*(.*?)\s*$", body, re.M)
    return match.group(1).strip() or None if match else None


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
    """精确状态判定：与 taskrail/scripts/task_state.py 保持完全一致。"""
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


def preflight_fields(task_root: Path) -> dict[str, str]:
    plan_md = task_root / "PLAN.md"
    if not plan_md.is_file():
        return {}
    sec = section(plan_md.read_text(encoding="utf-8"), "开工前提")
    if not sec:
        return {}
    labels = list(PREFLIGHT_LABEL.finditer(sec))
    ends = [item.start() for item in labels[1:]] + [len(sec)]
    return {item.group(1): sec[item.end():end].strip().lstrip("-* ") for item, end in zip(labels, ends)}


def compute_approval_fingerprint(task_root: Path, criterion: str) -> dict:
    """确定性批准内容指纹：与 taskrail/scripts/task_state.py 保持完全一致。"""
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
    found = [m.group(1).lower() for m in APPROVAL_FINGERPRINT_LINE.finditer(text)]
    if not found:
        return None, False
    if len(set(found)) > 1:
        return None, True
    return found[0], False


def effective_approval_file(task_root: Path) -> tuple[Path | None, bool]:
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
        criterion = parse_meta(task_md.read_text(encoding="utf-8")).get("criterion", "") if task_md.is_file() else ""
    expected = compute_approval_fingerprint(task_root, criterion)["fingerprint"]
    if recorded is None:
        if legacy:
            return "approved_legacy", path, True, "freshness-unverified: legacy approve/APPROVED.md 无批准指纹，新鲜度未验证"
        return "unstamped", path, False, "approval-unstamped"
    if recorded != expected:
        return "stale_fingerprint", path, legacy, f"批准指纹失配（记录 {recorded} != 当前 {expected}），方案或判据已变更须重新批准"
    return "approved", path, legacy, ""


def has_design_docs(task_root: Path) -> bool:
    design_dir = task_root / "design"
    if not design_dir.is_dir():
        return False
    return any(p.name not in NON_APPROVAL_DESIGN_DOCS for p in design_dir.glob("*.md"))


def high_consequence(task_root: Path) -> bool:
    return preflight_fields(task_root).get("出错后果", "").startswith("高")


def normalize_criterion_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "").strip())


def roadmap_child_criterion(parent_root: Path, child_slug: str) -> tuple[bool, str | None]:
    roadmap = parent_root / "ROADMAP.md"
    if not roadmap.is_file():
        return False, None
    item_idx: int | None = None
    crit_idx: int | None = None
    for line in roadmap.read_text(encoding="utf-8").splitlines():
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
            if re.sub(r"[`*_\s]", "", cells[item_idx]) == child_slug:
                return True, normalize_criterion_text(cells[crit_idx])
    return True, None


def resolve_parent_slug(slug: str, meta: dict[str, str]) -> tuple[str | None, str | None]:
    parts = slug.strip("/").split("/")
    expected = parts[0] if (len(parts) == 3 and parts[1] == "subtasks") else None
    raw_parent = meta.get("parent", "").strip()
    actual = None if raw_parent.lower() in {"", "null", "none", "~"} else raw_parent
    if actual is not None and not SAFE_ID.fullmatch(actual):
        return expected, f"TASK.md parent 字段非法：{actual!r}"
    if expected is None and actual is not None:
        return None, f"根任务 TASK.md 不得声明非空 parent（meta={actual!r}），禁止跨任务借用批准"
    if expected is not None and actual is not None and actual != expected:
        return expected, f"子任务 TASK.md parent 与任务路径不一致（meta={actual!r}, path={expected!r}）"
    return expected, None


def _approval_error(status: str, detail: str, task_hint: str, prefix: str = "") -> str:
    if status == "unstamped":
        return (
            f"{prefix}approval-unstamped: reviews/APPROVED.md 缺「- 批准指纹：sha256:...」；"
            f"若确认原批准仍覆盖当前方案，运行 `task_state.py approval-digest <workspace> {task_hint} --stamp` 补印，否则重入 approve"
        )
    if status == "stale_fingerprint":
        return f"{prefix}reviews/APPROVED.md {detail}"
    return f"{prefix}已有 APPROVED.md 但结论未批准（{detail or '不可用 not-required 跳过'}）"


def check_approval(task_root: Path, ongoing: Path, slug: str, meta: dict[str, str], body: str) -> tuple[list[str], list[str]]:
    valid_states = {"approved", "approved_legacy"}
    parent, parent_err = resolve_parent_slug(slug, meta)
    approval = field(body, "批准") or ""
    not_required = approval.startswith("not-required:") and len(approval.removeprefix("not-required:").strip()) > 0
    c_status, c_path, _, c_detail = task_approval_status(task_root, meta.get("criterion", ""))
    errors: list[str] = [parent_err] if parent_err else []
    warnings: list[str] = []

    if c_status == "approved_legacy" and c_detail:
        warnings.append(c_detail)

    if parent:
        parent_root = ongoing / parent
        p_status, p_path, _, p_detail = task_approval_status(parent_root)
        if p_status == "approved_legacy" and p_detail:
            warnings.append(f"父任务 {p_detail}")
        parent_needs = has_design_docs(parent_root) or high_consequence(parent_root) or p_path is not None
        if parent_needs and p_status not in valid_states:
            errors.append(_approval_error(p_status, p_detail, parent, prefix="父任务 "))
        if c_path is not None:
            if c_status not in valid_states:
                errors.append(_approval_error(c_status, c_detail, slug))
            return errors, warnings
        if has_design_docs(task_root) or high_consequence(task_root):
            if p_status not in valid_states:
                errors.append("存在 design 文档或出错后果为高，须先落结论为批准的 reviews/APPROVED.md（not-required 不适用）")
                return errors, warnings
            leaf = slug.strip("/").split("/")[-1]
            has_rm, rm_crit = roadmap_child_criterion(parent_root, meta.get("slug") or leaf)
            if has_rm and (rm_crit is None or rm_crit != normalize_criterion_text(meta.get("criterion", ""))):
                errors.append("子任务 criterion 未被父 ROADMAP.md 覆盖，须更新重批父 ROADMAP 或落本任务 reviews/APPROVED.md")
            return errors, warnings
        if p_status in valid_states or not_required:
            return errors, warnings
        errors.append("缺结论为批准的 reviews/APPROVED.md 或 approve/APPROVED.md；router 判定无需 approve 时须在交接节写 `批准：not-required: <理由>`")
        return errors, warnings

    if c_path is not None:
        if c_status not in valid_states:
            errors.append(_approval_error(c_status, c_detail, slug))
        return errors, warnings
    if has_design_docs(task_root) or high_consequence(task_root):
        errors.append("存在 design 文档或出错后果为高，须先落结论为批准的 reviews/APPROVED.md（not-required 不适用）")
        return errors, warnings
    if not not_required:
        errors.append("缺结论为批准的 reviews/APPROVED.md 或 approve/APPROVED.md；router 判定无需 approve 时须在交接节写 `批准：not-required: <理由>`")
    return errors, warnings


def check(root: Path, slug: str) -> dict:
    ongoing = root / "tasks" / "ongoing"
    task_md = ongoing / slug / "TASK.md"
    res: dict = {"task_md": str(task_md), "slug": slug, "errors": [], "warnings": [], "bypass": None}
    if not valid_task_path(slug):
        res["errors"].append("task path 须为 <task-id> 或 <parent>/subtasks/<child>")
        return res
    try:
        task_md.resolve().relative_to(ongoing.resolve())
    except ValueError:
        res["errors"].append("task path 不能离开 workspace tasks/ongoing")
        return res
    if not task_md.is_file():
        res["errors"].append(f"TASK.md 不存在：{task_md}")
        return res
    text = task_md.read_text(encoding="utf-8")
    meta, meta_source = parse_meta_with_source(text)
    res.update(status=meta.get("status"), phase=meta.get("phase"), current_ref=meta.get("current_ref"), execution=meta.get("execution"))

    bypass = meta.get("gate_bypass", "")
    if bypass and bypass.lower() not in ("null", "none", "~"):
        if meta_source != "frontmatter":
            res["errors"].append("gate_bypass 必须声明在 TASK.md 顶部 YAML frontmatter 中。")
        elif meta.get("status") != "active":
            res["errors"].append(f"gate_bypass 仅在 status: active 时生效，实为 {meta.get('status')!r}。")
        elif BYPASS_TOKEN.fullmatch(bypass.strip()):
            res["bypass"] = bypass
            res["bypassed"] = True
            res["warnings"].append("BYPASS：用户原话确认豁免；未核对项必须在 decisions / SUMMARY 中按实际降级记录。")
            return res
        else:
            res["errors"].append("gate_bypass 须严格为 `[YYYY-MM-DD ]user-confirmed: <不少于4字的用户原话>`。")

    body = section(text, "交接")
    if body is None:
        res["errors"].append("缺「## 交接」节（OpenSpec handoff 载荷）")
        return res

    legacy = meta.get("status") == "handed-off"
    if legacy:
        if meta.get("phase") not in ALLOWED_PHASES:
            res["errors"].append(f"legacy phase 须为 {'/'.join(ALLOWED_PHASES)}，实为 {meta.get('phase')!r}")
    else:
        if meta.get("status") != "active":
            res["errors"].append(f"status 须为 active，实为 {meta.get('status')!r}")
        if meta.get("execution") != "openspec":
            res["errors"].append("execution 须为 openspec；direct 不走本入口门")
        if meta.get("current_ref") not in ALLOWED_REFS:
            res["errors"].append(f"current_ref 须为 {'/'.join(ALLOWED_REFS)}，实为 {meta.get('current_ref')!r}")

    if not meta.get("criterion"):
        res["errors"].append("元信息缺 criterion（完成判据原文）")
    parts = [p for p in slug.strip('/').split('/') if p]
    leaf = parts[-1]
    allowed_drivers = {f"{leaf}-driver"}
    preferred_driver = f"{leaf}-driver"
    if len(parts) == 3 and parts[1] == "subtasks":
        preferred_driver = f"{parts[0]}--{parts[2]}-driver"
        allowed_drivers.add(preferred_driver)
    if meta.get("driver") not in allowed_drivers:
        res["errors"].append(f"driver 须为 {preferred_driver!r}，实为 {meta.get('driver')!r}")

    app_errors, app_warnings = check_approval(task_md.parent, ongoing, slug, meta, body)
    res["errors"].extend(app_errors)
    res["warnings"].extend(app_warnings)

    cls = field(body, "交付类别")
    packs = field(body, "适用门包")
    res["delivery_class"], res["gate_packs"] = cls, packs
    if not cls:
        res["errors"].append("交接载荷缺「交付类别」（无交付产出写「不适用」）")
    if not packs:
        res["errors"].append("交接载荷缺「适用门包」（不适用写「无」）")
    if cls and re.search(r"web\s*-?\s*ui", cls, re.I):
        for name in ("Active Instance 根路径", "contract digest", "binding digest", "projection digest"):
            if not field(body, name):
                res["errors"].append(f"Web UI 交接载荷缺「{name}」")
    return res


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace_root")
    parser.add_argument("slug", help="task id or <parent>/subtasks/<child>")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.workspace_root)
    if not root.is_dir():
        print(f"USAGE: workspace_root 不是目录：{root}", file=sys.stderr)
        return 2
    result = check(root, args.slug)
    ok = not result["errors"]
    result["ok"] = ok
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for warning in result["warnings"]:
            print(f"WARN  {warning}")
        for error in result["errors"]:
            print(f"FAIL  {error}")
        if ok and result.get("bypassed"):
            print("BYPASS  OpenSpec handoff 经用户原话豁免（非完整门禁通过）")
        else:
            print("PASS  OpenSpec handoff 成立" if ok else f"BLOCK  {REDIRECT}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
