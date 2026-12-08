# Wave 1：修复 Gate 3 只读/强证据冲突、补齐 MCP 与落盘确认门及核心契约测试

- target: skills/trouble-grill
- mode: update
- patch: 20261208-094800-wave1-gate3-readonly-and-mcp-confirm
- risk: high
- status: proposed

## Intent

1. 在 `SKILL.md` 明确排查默认只读与反事实实验安全护栏（仅在隔离可逆环境做干预，共享/线上环境必须先获用户确认）。
2. 在 Gate 3 允许只读/线上环境通过自然对照或排除混淆变量建立因果（达 `strong`，收口注明未做干预盲区），消除与 L41 `strong` 可 `confirmed` 的矛盾。
3. 为外部持久记忆（MCP）同步与非 `taskrail` 独立排查首次落盘补齐用户确认门禁。
4. 在 `tests/test_trouble_grill_contract.py` 补全核心四道门、只读护栏与 MCP 确认门守卫断言。

## Conflict check

保留全部既有 `WikiDataHandoffContract` 断言；控制 `SKILL.md` 在 8192 B 以内。

## Rationale

原 Gate 3 写死干预反事实导致线上/只读排查陷入逻辑死锁或冒险改环境；原落盘节自动同步外部 MCP 缺少用户确认门；原单测完全未覆盖核心四道门。

## Files

- `skills/trouble-grill/SKILL.md`
- `skills/trouble-grill/tests/test_trouble_grill_contract.py`

## Validation

- `git apply --check --recount skills/trouble-grill/patches/20261208-094800-wave1-gate3-readonly-and-mcp-confirm/change.patch`
- `python3 -m unittest discover -s skills/trouble-grill/tests -p 'test_*.py'`
