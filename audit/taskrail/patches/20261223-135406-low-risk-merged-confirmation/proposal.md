# 低风险任务合并意图与计划确认

- target: skills/taskrail
- mode: update
- patch: 20261223-135406-low-risk-merged-confirmation
- risk: medium
- status: proposed

## Intent

合并确认从「单一明确小改」放宽到「低风险任务」：未命中 design / approve / decompose、可用 git 还原、不涉公共契约 / schema / 迁移 / 共享配置 / 新增依赖 / 真阻塞动作，且只读摸底后步骤与验证已明确。非目标：重大改动、契约变更与危险动作的停点不变。

## Conflict check

`confirm-protocol.md` 为唯一条件来源，`intent.md` 指向它；`plan.md`、`docs/task-flow/README.md` 与 eval 同步。

## Rationale

同一个低风险任务连停两次，第二次确认几乎没有新信息。

## Files

- skills/taskrail/references/confirm-protocol.md
- skills/taskrail/references/intent.md
- skills/taskrail/references/plan.md
- skills/taskrail/tests/test_confirm_contract.py
- skills/taskrail/evals/cases.yaml

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- 行为评测（claude）：`low-risk-merges-two-confirmations`、`goal-still-stops-on-major-change` 通过
