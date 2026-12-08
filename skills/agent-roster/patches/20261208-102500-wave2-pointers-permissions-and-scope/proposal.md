# Proposal: 修复 agent-roster 瘦身后断链、固化路径冲突、本机执行边界与 flow 权限衔接

- **Target**:
  - `skills/agent-roster/SKILL.md`
  - `skills/agent-roster/references/roles.md`
  - `skills/agent-roster/references/selection.md`
  - `skills/agent-roster/references/maintenance.md`
  - `skills/agent-roster/references/trace-format.md`
  - `skills/agent-roster/references/flow-stages.md`
  - `skills/agent-roster/tests/gate_lines.txt`
- **Risk**: low（文档断链修复、权限/固化冲突对齐与门禁锁同步）

## Problem
1. 瘦身迁移后存在 4 处指向旧位置的断链（`SKILL.md:73`、`roles.md:30`、`selection.md:5,42`、`maintenance.md:28`）。
2. `trace-format.md:39` 把写入私有 `routing.md` 写成走 `$skill-upgrader` `patches/`，与 `maintenance.md:27-28`（私有规则直写 `routing.md`，脱敏通用规律才走 `patches/`）冲突。
3. `SKILL.md:4,11` 宣称「跨机器 / 多机派单」，但 `maintenance.md:49` 明确第一版仅支持本机执行、跨机执行不在范围内。
4. `SKILL.md:58-59`（评审只读、可写仅实施）与 `flow.md:61`（定方案/代码评审可写）未在主文件声明 Stage 级例外；`flow-stages.md` 调用 `$way2cr` 需显式传 `save=yes`，`wrap-up` 缺少 `$session-wrap` 衔接。

## Changes
1. 修复全部 4 处瘦身后断链，并按门禁锁规则同步 `tests/gate_lines.txt` 对应 3 条修正行。
2. 对齐 `trace-format.md:39` 与 `maintenance.md:27-28` 的私有 `routing.md` vs 公开仓 `patches/` 两条固化路径。
3. 将 `SKILL.md:4,11` 校准为「本机受控委派执行、支持多机 Endpoint 名册登记」。
4. 在 `SKILL.md` 补充 flow Stage 级写权限例外声明，并在 `flow-stages.md` 补 `$way2cr` 显式 `save=yes` 与 `wrap-up` 转 `$session-wrap` 衔接。

## Verification
- `python3 -m unittest discover -s skills/agent-roster/tests -p 'test_*.py'`
- `make check-names && make check-style`
