# 对齐证据门槛、跨 Skill 修改范围和审计目录

- target: skills/skill-upgrader
- mode: update
- patch: 20261223-195531-align-scope-and-evidence
- risk: medium
- status: proposed

## Intent

统一各模式细则与入口、审计协议的既有约束。多次执行支持同一模式后才提进化建议。按目标 Skill 分 patch，审计目录遵循宿主约定。

## Conflict check

接续 20261223-195531-test-before-apply 的工作流。保留显式触发和风险确认。

## Rationale

避免把单次事件当作进化依据，把跨 Skill 检索当作修改授权，或将审计记录固定放入安装内容。

## Files

- skills/skill-upgrader/references/evolve.md 明确多次执行的前提
- skills/skill-upgrader/references/workflow.md 按授权范围处理引用方
- skills/skill-upgrader/references/self-upgrade.md 区分升级产物和审计目录
- skills/skill-upgrader/tests/test_skill_upgrader_contract.py 守卫三处约束

## Validation

- 在前一份 patch 的草稿上跑 python3 -m pytest skills tests -q 和 make check-names check-style
- 依次正向 git apply --check --recount，应用后核对文件、git diff --check、测试和仓级门禁
