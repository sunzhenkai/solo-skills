# Proposal: 下沉 trouble-grill 落盘细则至 references/persistence.md

- **Target**:
  - `skills/trouble-grill/SKILL.md`
  - `skills/trouble-grill/references/persistence.md` (new)
  - `skills/trouble-grill/tests/test_trouble_grill_contract.py`
- **Risk**: low（信息阶梯下沉，保持全部门禁与落盘契约不变）

## Problem
`trouble-grill/SKILL.md` 达 8,179 B（逼近 8KB 上限），其中「落盘」模板、位置优先级与归档细则占 2.2 KB，属按需细则。

## Changes
1. 新增 `references/persistence.md` 承载落盘格式、保存位置优先级、MCP 记忆确认门与知识库归档/弯路复盘衔接。
2. `SKILL.md` 保留 3 行核心铁律与一层直链 `[references/persistence.md](references/persistence.md)`。
3. 更新 `tests/test_trouble_grill_contract.py` 覆盖 `SKILL.md` + `references/persistence.md` 并校验 `SKILL.md` 体积。

## Verification
- `python3 -m unittest discover -s skills/trouble-grill/tests -p 'test_*.py'`
- `make check-style`
