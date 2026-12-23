# 修复异源 code review 发现的 handoff 门禁缺陷（CR 加固）

- target: skills/taskflow
- mode: update
- patch: 20261223-224400-cr-hardening-fixes
- risk: medium
- status: proposed

## Intent

1. [P1] `scripts/check_handoff.py`：`resolve_parent_slug()` 仅以任务路径推导父任务，强校验根任务不得声明非空 `parent`、子任务 `parent` 不得与路径冲突。
2. [P1] `scripts/check_handoff.py`：同步 `task_state.py` 的 `VERDICT_ONLY`、`STATUS_RESULT`、`DISQUALIFY_VERDICT` 与 `STANDALONE_REJECT` 规则，保持双脚本批准判定零漂移。
3. [P2] `scripts/check_handoff.py`：无 frontmatter 时 `parse_meta_with_source()` 仅扫描首个二级标题前的头部元信息；`gate_bypass` 仅在 YAML frontmatter 且 `status: active` 时生效。
4. 补充对应回归测试（`tests/test_check_handoff.py`）。

非目标：不改动既有合法首次补齐 `criterion` 工作流（保留 `test_task_state.py:348-373` 契约）；不改动 `confirm-protocol.md`。

## Conflict check

叠加于 `20261223-213200-hardening-handoff-0a`、`20261223-213800-approval-fingerprint-0b` 与 `20261223-215500-phase2-openai-yaml`。

## Rationale

关闭异源 code review 复现确认的跨任务借用批准、批准判定漏判与正文伪造 `gate_bypass` 漏洞。

## Files

- skills/taskflow/scripts/check_handoff.py
- skills/taskflow/tests/test_check_handoff.py

## Validation

- 增量 `change.patch` 及全阶段链连续反向 `git apply --check --recount -R` 至 `HEAD` 字节一致
- 受影响测试、`tests/test_behavior_evals.py`、`make check-names`、`make check-style`、`git diff --check`、公开仓隐私扫描
