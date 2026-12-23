# 对齐 way2better 中 agent-docs 与 skill-upgrader 的正交路由表述

- target: skills/way2better
- mode: update
- patch: 20261215-174200-align-agent-docs-upgrader-routing
- risk: medium
- status: proposed

## Intent

消除 `way2better` 将「新建 Skill 交 `agent-docs` / 修改已有 Skill 交 `skill-upgrader`」按生命周期硬切的旧表述，对齐为「修改已有 Skill 由 `agent-docs` 指导与审阅正文、经 `skill-upgrader` 走审计流程落地」。

非目标：不调整五步闭环、L1–L6 杠杆阶梯与其他相邻 Skill 边界。

## Conflict check

与配套 patch 协同，消除跨 Skill 边界互指冲突：
- `skills/agent-docs/patches/20261215-174200-orthogonal-role-with-skill-upgrader`（`skills/agent-docs`）
- `skills/skill-upgrader/patches/20261215-174200-orthogonal-role-with-agent-docs`（`skills/skill-upgrader`）

## Rationale

`way2better` 是提效改造的上游分派入口，若继续把修改已有 Skill 单独指给 `skill-upgrader` 而忽略 `agent-docs`，会在入口层延续两者割裂。

## Files

- `skills/way2better/SKILL.md`：更新 §定位与相邻 Skill 边界（L15）及步骤 5 路由项（L79）。
- `skills/way2better/references/leverage-and-routing.md`：更新 Skill 演进门禁（L25）与下游落地路由表（L36）。
- `skills/way2better/tests/test_way2better_contract.py`：新增已有 Skill 修改路由同时锚定 `agent-docs` 与 `skill-upgrader` 的守卫断言。

## Validation

- 应用前：`git apply --check --recount skills/way2better/patches/20261215-174200-align-agent-docs-upgrader-routing/change.patch`
- 应用后：`git diff --check -- skills/way2better`、`python3 -m pytest skills/way2better/tests tests -q`、`make check-names && make check-style`
