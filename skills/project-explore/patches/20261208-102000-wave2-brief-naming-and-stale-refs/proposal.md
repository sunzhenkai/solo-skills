# Proposal: 消除 project-explore 报告命名冲突、前置 phases 指针并清理过时 wiki-data 引用

- **Target**:
  - `skills/project-explore/SKILL.md`
  - `skills/project-explore/references/phases.md`
  - `skills/project-explore/evals/cases.yaml`
  - `skills/project-explore/agents/openai.yaml`
- **Risk**: low（文档一致性与残留旧名清理，不改动任何锁定门禁句）

## Problem
1. `SKILL.md:28` 称 explore 产出 `ExplorationBrief 五部分齐全`，但 `phases.md` 把 `ExplorationBrief` 用于子代理回传、把用户报告称为「五部分探索报告」且强制输出 `写入/外部变更：无` 空行。
2. `phases.md` 指针位于 L74 靠后，且未说明下游 `project-atlas` / 既有知识库缺失时的降级交付。
3. `evals/cases.yaml` 与 `agents/openai.yaml` 仍残留 `wiki-data` 硬编码。

## Changes
1. 在 `SKILL.md` 阶段选择节前置 `references/phases.md` 指针，统一 explore 产出命名，补充下游缺失时只交付结构化建议的降级口径，并避免无歧义时硬插阶段声明。
2. 在 `phases.md` 将子代理内部简报更名为 `WorkerBrief`，纯只读探索省略 `写入/外部变更：无` 空行。
3. 清理 `evals/cases.yaml` 与 `agents/openai.yaml` 中的过时 `wiki-data` 引用。

## Verification
- `python3 -m unittest discover -s skills/project-explore/tests -p 'test_*.py'`
- `make check-names && make check-style`
