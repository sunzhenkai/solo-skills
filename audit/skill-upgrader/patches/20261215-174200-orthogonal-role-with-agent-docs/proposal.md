# 明确 skill-upgrader 为升级审计流程并引入 agent-docs 内容指导与审阅指针

- target: skills/skill-upgrader
- mode: update
- patch: 20261215-174200-orthogonal-role-with-agent-docs
- risk: medium
- status: proposed

## Intent

明确 `skill-upgrader` 负责已有 Skill 的升级与审计流程，并在 `update` 与 `evolve` 改写正文或 `references/` 时，以条件指针引入 `agent-docs` 作为起草前的内容/剪枝准则源与校验时的审阅基准。

非目标：不复制 `agent-docs` 正文准则，不改变 `patches/` / `evolutions/` 审计协议、模式门禁与风险门禁。

## Conflict check

与配套 patch 协同，消除跨 Skill 边界互指冲突：
- `skills/agent-docs/patches/20261215-174200-orthogonal-role-with-skill-upgrader`（`skills/agent-docs`）
- `skills/way2better/patches/20261215-174200-align-agent-docs-upgrader-routing`（`skills/way2better`）

## Rationale

此前 `skill-upgrader` 将 `agent-docs` 仅定位为「从零创建 / 只读评审」，`workflow.md` 与 `evolve.md` 在起草与验证环节均未引用 `agent-docs`，导致所有经由 `skill-upgrader` 的更新缺少信息落点、SSOT、删沉积与过拟合把关。加入条件指针后，所有上游调用方自动继承内容标准。

## Files

- `skills/skill-upgrader/SKILL.md`：更新「与相关 Skill 的关系」表，明确「流程 vs 内容指导与审阅」正交分工。
- `skills/skill-upgrader/references/workflow.md`：在步骤 2（提案/起草）与步骤 6（应用与验证）增加指向 `agent-docs` 的条件指针。
- `skills/skill-upgrader/references/evolve.md`：在 §4 Patch Skill 增加指向 `agent-docs` 起草剪枝与 `references/review.md` 审阅维度的条件指针。
- `skills/skill-upgrader/tests/test_skill_upgrader_contract.py`：更新分工表断言并新增内容指导与审阅指针守卫断言。

## Validation

- 应用前：`git apply --check --recount skills/skill-upgrader/patches/20261215-174200-orthogonal-role-with-agent-docs/change.patch`
- 应用后：`git diff --check -- skills/skill-upgrader`、`python3 -m pytest skills/skill-upgrader/tests tests -q`、`make check-names && make check-style`
