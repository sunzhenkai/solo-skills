# 修复异源 code review 发现的门禁与证据缺陷（CR 加固）

- target: skills/taskrail
- mode: update
- patch: 20261223-224400-cr-hardening-fixes
- risk: medium
- status: proposed

## Intent

1. [P0] `scripts/task_state.py` + `references/approve.md`：`approval-digest --stamp` 仅允许首次补印或同指纹幂等执行，遇已有失配或冲突指纹直接报错要求重入 `approve`。
2. [P1] `scripts/task_state.py`：在 `update_task`、`check_approval_gate`、`reconcile` 强校验 `TASK.md` `parent` 与任务路径严格一致且为合法 ID，阻断根任务伪造 `parent` 借用他人批准。
3. [P1] `scripts/task_state.py`：`DISQUALIFY_VERDICT` 补「附加条件/前置条件/须...后」，扩展 `VERDICT_ONLY` / `STATUS_RESULT` 标签并拦阻非备注行独立驳回声明。
4. [P1] `scripts/task_state.py`：`SUMMARY_OUTCOME` 分数收紧为非零满分数 `\b([1-9]\d*)/\1\b`，且 `valid_verify_line()` 拒绝 `0/10`、`1/10`、`9/10 通过`、`0/0` 等未满分数。
5. [P1/P2] `scripts/record_evidence.py`：`mutated_during_run` 同时阻断 `run`（`ok=False`, exit 1）与 `check`；未跟踪路径按原始字节 `hex()` 写入 manifest，消除非 UTF-8 文件名 `UnicodeEncodeError` 崩溃。
6. 补充对应回归测试（`tests/test_task_state.py`、`tests/test_record_evidence.py`）。

非目标：不改动既有合法首次补齐 `criterion` 工作流（保留 `test_task_state.py:348-373` 契约）；不改动 `confirm-protocol.md`。

## Conflict check

叠加于 `20261223-213200-hardening-gates-0a`、`20261223-213800-approval-fingerprint-0b`、`20261223-214600-phase1-consistency-evidence-and-docs` 与 `20261223-215500-phase2-openai-yaml`。

## Rationale

关闭异源 code review 复现确认的 1 条 P0、4 条 P1 与 1 条 P2 缺陷。

## Files

- skills/taskrail/references/approve.md
- skills/taskrail/scripts/record_evidence.py
- skills/taskrail/scripts/task_state.py
- skills/taskrail/tests/test_record_evidence.py
- skills/taskrail/tests/test_task_state.py

## Validation

- 增量 `change.patch` 及全阶段链连续反向 `git apply --check --recount -R` 至 `HEAD` 字节一致
- 受影响测试、`tests/test_behavior_evals.py`、`make check-names`、`make check-style`、`git diff --check`、公开仓隐私扫描
