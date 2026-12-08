# Proposal: 精简 taskflow 描述并移除 7 行自进化样板文件 references/self-evolution.md

- **Target**:
  - `skills/taskflow/SKILL.md`
  - `skills/taskflow/references/self-evolution.md` (deleted)
  - `skills/taskflow/tests/test_taskflow_contract.py`
- **Risk**: low（消除与 AGENTS.md 约定冲突的 7 行样板文件并精简 description）

## Problem
1. `taskflow/references/self-evolution.md` 仅 7 行，纯属各 skill 不应复制的自进化样板，且与全仓其余 skill 统一使用「经验沉淀与正文演进走 `skill-upgrader`」一句指针的做法不一致。
2. `description` 达 194 字，可压至 ~130 字。

## Changes
1. 删除 `references/self-evolution.md`，在 `SKILL.md` 末尾改为一句指向 `skill-upgrader` 的指针。
2. 精简 `description` 至 ~126 字，保留全部核心触发词。
3. 同步更新 `tests/test_taskflow_contract.py` 的 `test_self_evolution_out_of_runtime`。

## Verification
- `python3 -m unittest discover -s skills/taskflow/tests -p 'test_*.py'`
- `make check-style`
