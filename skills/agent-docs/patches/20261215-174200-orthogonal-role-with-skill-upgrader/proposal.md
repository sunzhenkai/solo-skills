# 明确 agent-docs 与 skill-upgrader 按「内容 vs 流程」正交分工

- target: skills/agent-docs
- mode: update
- patch: 20261215-174200-orthogonal-role-with-skill-upgrader
- risk: high
- status: proposed

## Intent

把 `agent-docs` 的定位从「仅负责从零创建与独立只读评审」修正为「提示词与文档内容的设计准则、剪枝指导与质量审阅者」（覆盖新建、更新 `AGENTS.md`、评审，以及修改已有 Skill 时的正文起草与自审），同时明确已有 Skill 的升级与审计流程仍由 `skill-upgrader` 执行。

非目标：不绕过 `skill-upgrader` 直接编辑已有 Skill 生产正文；不改变 `skill`/`instructions`/`review` 三条路径的细则结构。

## Conflict check

与配套 patch 协同，消除跨 Skill 边界互指冲突：
- `skills/skill-upgrader/patches/20261215-174200-orthogonal-role-with-agent-docs`（`skills/skill-upgrader`）
- `skills/way2better/patches/20261215-174200-align-agent-docs-upgrader-routing`（`skills/way2better`）

## Rationale

原先 `description` 对 `SKILL.md` 仅写「从零设计」，正文第 19 行又将「已有 Skill 的正文修改」整块让渡给 `skill-upgrader`，导致修改已有 Skill 时 `agent-docs` 在触发与流程两端双向隐身，容易产生双源维护与沉积残留。改为正交分工后，改已有 Skill 也能稳定受 `agent-docs` 指导与审阅。

## Files

- `skills/agent-docs/SKILL.md`：更新 `description` 触发分支、第 19 行正交分工说明，以及第 3–4 节适用范围标题。
- `skills/agent-docs/references/review.md`：第 74 行同步写明已有 Skill 修复时由 `agent-docs` 指导正文起草、交由 `skill-upgrader` 走升级与审计流程。
- `skills/agent-docs/evals/cases.yaml`：更新 `existing-skill-change-hands-off` 案例期望。
- `skills/agent-docs/tests/test_agent_docs_contract.py`：同步更新分工契约断言并新增触发与正交分工守卫。

## Validation

- 应用前：`git apply --check --recount skills/agent-docs/patches/20261215-174200-orthogonal-role-with-skill-upgrader/change.patch`
- 应用后：`git diff --check -- skills/agent-docs`、`python3 -m pytest skills/agent-docs/tests tests -q`、`make check-names && make check-style`
