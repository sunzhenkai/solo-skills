# 外部引擎审查增加范围与工具调用软预算

- target: skills/way2cr
- mode: update
- patch: 20261218-162200-external-agents-tool-budget
- risk: medium
- status: proposed

## Intent

在外部 Agent 引擎审查细则中明确只读工具调用软上限（默认 ≤20 次，优先一次拉取目标 diff 与底线文件，仅对 P0/P1 候选下钻相邻实现），避免大仓审查因无界探索在超时前截断输出；不改变引擎选择门禁、只读约束或分级口径。

## Conflict check

与 `skills/way2cr/SKILL.md` 及 `references/builtin-review.md` 既有审查效率约束一致；配套 `skills/agent-roster/patches/20261218-162200-readonly-tool-budget/` 同步覆盖 `acpx` 委派路径。

## Rationale

大仓 MR 外部审查在未限工具调用次数时易因深度遍历耗尽超时窗口；加上软上限与优先级下钻规则后可在 5 分钟内稳定产出有效 P0~P3 findings，并通过契约测试守卫。

## Files

- `skills/way2cr/references/external-agents.md`：在共用前提与无头审查 prompt 要求中补充范围与工具调用软预算（默认 ≤20 次）。
- `skills/way2cr/tests/test_skill_contract.py`：新增契约断言 `test_external_agents_tool_call_budget`。

## Validation

- `git apply --check --recount skills/way2cr/patches/20261218-162200-external-agents-tool-budget/change.patch`
- `git diff --check -- skills/way2cr/references/external-agents.md skills/way2cr/tests/test_skill_contract.py`
- `python3 -m unittest discover -s skills/way2cr/tests`
