# Proposal: 对齐 taskrail close 与 session-wrap 的未合入分支收口状态

- **Target**: `skills/taskrail/references/close.md`
- **Risk**: low（文档状态契约对齐，不改脚本接口）

## Problem
`taskrail/references/close.md` 此前要求 verify 通过后一律立即置 `done` 并同轮归档，与 `session-wrap` 中「改动仍在本地任务分支且尚未推送或合入默认分支时，保持 `active` 待合入断点，不提前归档 `done`」的规则冲突。

## Changes
1. 在 `close.md` 第 4 步按分支交付态分流：已合入/已提 MR/无待合入分支时同轮 `done` + `task_state.py archive` 归档；仍在本地任务分支且尚未推送/合入时写完 `SUMMARY.md` 保持 `status: active`、`current_ref: close` 并移交 `session-wrap`。
2. 在「完成归档」一节同步明确归档前提与 `task_state.py archive` 调用，保留整树移动语义。

## Verification
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
- `make check-names && make check-style`
