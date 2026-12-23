# worktree 基线可核对，驳回的批准不放行

- target: skills/taskflow
- mode: update
- patch: 20261223-192212-baseline-and-approval-verdict
- risk: medium
- status: proposed

## Intent

1. `prepare_worktree.py` 增加 `--fetch`，并返回 `base_commit`、`remote_behind`、`source_head_matches_base`；恢复时沿用登记的 base。
2. `check_handoff.py` 读取 `APPROVED.md` 的结论，驳回或待定不算批准。
3. 执行纪律增加两处自检：动手前核对基线与关键前提，提交前对照「验收对照」读完整 diff。

非目标：默认仍不联网；基线差距只提示，不阻断。

## Conflict check

配套 `skills/taskrail` 的同时间戳 patch `preflight-gate`：它定义 PLAN「开工前提」，本 patch 提供基线数据并在执行时核对。`approval_granted()` 与 `task_state.py` 的同名函数规则一致，修改时须同步。

## Rationale

源仓 checkout 与任务基线不一致时，按旧代码定的方案要到合并才发现；恢复 worktree 时登记的 base 会被默认基线覆盖；`APPROVED.md` 写了驳回也会放行。

## Files

- skills/taskflow/SKILL.md
- skills/taskflow/evals/cases.yaml
- skills/taskflow/references/execution-discipline.md
- skills/taskflow/references/multi-worker.md
- skills/taskflow/references/worktree.md
- skills/taskflow/scripts/check_handoff.py
- skills/taskflow/scripts/prepare_worktree.py
- skills/taskflow/tests/test_check_handoff.py
- skills/taskflow/tests/test_prepare_worktree.py

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试、`make check-names`、`make check-style`
- 在临时 workspace 重放原先能空过的门禁场景
