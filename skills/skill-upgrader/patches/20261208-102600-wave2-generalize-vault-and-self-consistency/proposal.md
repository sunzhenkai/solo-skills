# Proposal: 泛化 skill-upgrader 快照协议、修复内部矛盾与示例 diff 并补齐运行时只读提示

- **Target**:
  - `skills/skill-upgrader/SKILL.md`
  - `skills/skill-upgrader/references/vault-protocol.md`
  - `skills/skill-upgrader/references/workflow.md`
  - `skills/skill-upgrader/references/patch-protocol.md`
  - `skills/skill-upgrader/references/evolve.md`
  - `skills/skill-upgrader/references/skill-injection.md`
  - `skills/skill-upgrader/references/examples-README.md`
  - `skills/skill-upgrader/references/experience-README.md`
  - `skills/skill-upgrader/tests/test_skill_upgrader_contract.py`
  - `skills/skill-upgrader/tests/gate_lines.txt`
- **Risk**: medium（泛化公开仓私有工具耦合、修复多处内部自相矛盾并同步门禁锁与契约测试）

## Problem
1. `SKILL.md`、`workflow.md`、`vault-protocol.md` 硬编码私有工具命令与标记名，且 `vault-protocol.md` 第 5 步把本地应用与远端快照推送/同步捆绑执行。
2. `evolve.md:134` 把生产 Skill 定义为「当前 Agent 实际加载的那份」，与 L162「不要改镜像」冲突；L186 含私有同步命令名；L207–218 输出英文 `key: value` 表单，与 `SKILL.md` 白话交付口径不一致。
3. `workflow.md:73` 存在悬空引用「下方 Final Validation」，`low` 风险门禁缺少用户已明确要求修订的前提，且 `update` 缺少仓级门禁校验提示；`patch-protocol.md:60` 的 diff 示例 hunk 行数不合法。
4. `skill-injection.md`、`examples-README.md`、`experience-README.md` 未注明安装副本运行时只读、仅在源仓写入。

## Changes
1. 泛化 `vault-protocol.md` 及相关引用为通用受管快照标记（如 `.vault-owned`）与占位 CLI，拆分「本地写入」与「推送/同步远端快照须二次确认」，同步更新 `test_skill_upgrader_contract.py`。
2. 修正 `evolve.md` 生产稿定义（源仓 `SKILL.md`）、泛化同步提示并改为白话交付结构。
3. 修复 `workflow.md` 的 `Final Validation` 链接、收紧 `low` 风险前提、补齐 `update` 仓级校验，并修正 `patch-protocol.md` 示例 hunk。
4. 在 `skill-injection.md`、`examples-README.md`、`experience-README.md` 补齐运行时只读提示，并同步 `gate_lines.txt` 对应行。

## Verification
- `python3 -m unittest discover -s skills/skill-upgrader/tests -p 'test_*.py'`
- `make check-names && make check-style`
