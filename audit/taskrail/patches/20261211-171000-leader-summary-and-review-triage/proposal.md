# Add task_state summary view and Leader P2/P3 review triage in goal mode

- target: skills/taskrail
- mode: update
- patch: 20261211-171000-leader-summary-and-review-triage
- risk: medium
- status: proposed

## Intent

1. 为 `task_state.py` 增加只读 `summary <workspace> [--json]` 子命令与 `taskrail summary` 入口，一次聚合活跃任务状态、待拍板项与待合入分支，支持并发多任务场景下的极简「汇报情况」。
2. 在 `review.md` 与 `confirm-protocol.md` 中明确 `goal` 模式下 P2 / P3 低优 Review findings 由编排者（Leader）按判据直接裁决修复或跳过并留痕，减少非关键打断（P0 / P1 门禁不变）。

## Conflict check

none。与 `agent-roster` 配套补齐并发编排降噪（`agent-roster` 另建独立 patch 处理角色槽位与批量确认）。

## Rationale

并行任务增多时，人需要单一汇总视图掌握阻塞与可合入分支，并把低优先级评审意见的取舍授权给 Leader 结合上下文决策，只在真正高风险或 Blocker/Major 停下来。

## Files

- `skills/taskrail/scripts/task_state.py`：新增 `summarize_tasks` / `format_summary` 与 `summary` 子命令
- `skills/taskrail/SKILL.md`：补充 `taskrail summary` 输入与调用说明
- `skills/taskrail/references/review.md`：补充 `goal` 模式下 P2 / P3 Leader 裁决与留痕规则
- `skills/taskrail/references/confirm-protocol.md`：同步 P2 / P3 不作为停点打断用户的规则
- `skills/taskrail/tests/test_task_state.py`：新增 `summary` 聚合单测
- `skills/taskrail/tests/test_confirm_contract.py`：新增 P2 / P3 Leader 裁决契约断言

## Validation

- `git apply --check --recount skills/taskrail/patches/20261211-171000-leader-summary-and-review-triage/change.patch`
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
- `git diff --check -- skills/taskrail/SKILL.md skills/taskrail/scripts/task_state.py skills/taskrail/references/review.md skills/taskrail/references/confirm-protocol.md skills/taskrail/tests/test_task_state.py skills/taskrail/tests/test_confirm_contract.py`
