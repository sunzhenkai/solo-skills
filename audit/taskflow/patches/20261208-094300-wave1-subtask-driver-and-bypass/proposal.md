# Wave 1：支持子任务父级限定 driver 防撞车并明确 gate_bypass 建档指引

- target: skills/taskflow
- mode: update
- patch: 20261208-094300-wave1-subtask-driver-and-bypass
- risk: medium
- status: proposed

## Intent

1. 在 `scripts/check_handoff.py` 为子任务 `<parent>/subtasks/<child>` 首选接受 `<parent>--<child>-driver`（兼容存量 `<child>-driver`），防止同一 workspace 下跨父任务同名子任务 driver 撞车。
2. 在 `SKILL.md` 收窄 `description` 无台账触发范围，明确子任务 driver 推荐 `<parent>--<child>-driver` 以及 `gate_bypass` 尚无 `TASK.md` 时的最小建档方式。
3. 在 `tests/test_check_handoff.py` 补回归断言。

## Conflict check

- 配套 patch：`skills/taskrail/patches/20261208-094200-wave1-state-gates-and-templates-link/`（同步接受 `<parent>--<child>-driver`）。
- 与 `taskflow` 全部 8 份测试文件兼容。

## Rationale

`prepare_worktree.py` 已采用 `<parent>--<child>` 防止跨父任务撞车，但 OpenSpec `driver` 仅取叶子名会在共享 `openspec/changes/` 中撞车；`description` 原句过宽易在无台账场景误触发。

## Files

- `skills/taskflow/scripts/check_handoff.py`
- `skills/taskflow/SKILL.md`
- `skills/taskflow/tests/test_check_handoff.py`

## Validation

- `git apply --check --recount skills/taskflow/patches/20261208-094300-wave1-subtask-driver-and-bypass/change.patch`
- `python3 -m unittest discover -s skills/taskflow/tests -p 'test_*.py'`
