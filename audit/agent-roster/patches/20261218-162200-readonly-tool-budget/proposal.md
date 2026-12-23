# 只读委派增加工具调用预算约束

- target: skills/agent-roster
- mode: update
- patch: 20261218-162200-readonly-tool-budget
- risk: medium
- status: proposed

## Intent

在受控执行规范中补充大仓只读评审/调研委派的工具调用软预算要求（写入 prompt 的 Constraints，默认 ≤20 次、仅高风险疑点下钻），防止受派方在 `timeout` 内无界探索导致输出前截断；不改动既有门禁与脚本接口。

## Conflict check

无冲突（不改动 `tests/gate_lines.txt` 任何冻结行）；配套 `skills/way2cr/patches/20261218-162200-external-agents-tool-budget/` 覆盖 `claude`/`codex` 直连路径。

## Rationale

只读委派若只设外层 `timeout` 而不设工具调用软上限，受派方易在大仓持续读取文件直至被强杀；实测设定软预算后可在超时内稳定收敛并输出有效结论。

## Files

- `skills/agent-roster/references/delegation-contract.md`：在「受控执行」新增 `1a. 只读委派设工具调用预算`。

## Validation

- `git apply --check --recount skills/agent-roster/patches/20261218-162200-readonly-tool-budget/change.patch`
- `git diff --check -- skills/agent-roster/references/delegation-contract.md`
- `python3 -m unittest discover -s skills/agent-roster/tests`
