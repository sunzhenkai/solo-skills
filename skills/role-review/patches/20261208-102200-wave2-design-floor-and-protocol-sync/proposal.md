# Proposal: 统一 role-review 的 design quality floor、修复断链与 protocol 空段口径

- **Target**:
  - `skills/role-review/SKILL.md`
  - `skills/role-review/references/inference-and-speed.md`
  - `skills/role-review/references/roles/design.md`
  - `skills/role-review/references/protocol.md`
- **Risk**: low（文档内部一致性修正，不放宽任何评审门禁）

## Problem
1. `SKILL.md:31` 指向 `inference-and-speed.md` 仅写「示例与调用样例」，弱化了视角推断与大目标优化的触发；`inference-and-speed.md:34` 指向不存在的「流程第 4 步」派发策略。
2. `references/roles/design.md` 的 quality floor 在 L15 列 6 项、L22 列 3 项，而正文实际标记 🔴 Blocker 的是 4 项（#1/#22/#23/#49）。
3. `SKILL.md` 缺少用户传入 `role-chat` 专属角色 ID 时的改走提示；`protocol.md` 未给脱离 `taskrail` 时的用户摘要兜底，且写「无则写无」与 `SKILL.md:45`「省略空区块」冲突。

## Changes
1. 在 `SKILL.md` 补 `role-chat` 专属角色提示，并强化 `inference-and-speed.md` 指针；修复 `inference-and-speed.md:34` 错位引用。
2. 统一 `design.md` L15/L22 与正文 4 项 🔴 Blocker quality floor（#1 破坏性确认/undo、#22 键盘可达、#23 focus 可见、#49 数据区四态/空态不崩）。
3. 在 `protocol.md` 补独立运行摘要口径并将「无则写无」对齐为「无则省略」。

## Verification
- `python3 -m unittest discover -s skills/role-review/tests -p 'test_*.py'`
- `make check-names && make check-style`
