# Require ADR promotion in taskrail close and done gates

- target: skills/taskrail
- mode: update
- patch: 20261211-170700-close-adr-gate
- risk: medium
- status: proposed

## Intent

将非平凡架构/选型/反直觉取舍决策的 ADR 沉淀接入 `taskrail` 的 `done.md` 与 `close.md` 知识闭环，避免关键决定滞留在任务台账 `SUMMARY.md` / `decisions.md` 而无法被后续新会话从代码仓发现。

## Conflict check

none。与 `domain-modeling` 的 ADR 三门槛（难逆转、无上下文反直觉、真实权衡）及 `docs/adr/` 目录约定保持一致，不强制普通小改写 ADR。

## Rationale

代码只表达“是什么”，ADR 补充“为什么选此不选彼”；在 `close` / `done` 门禁显式提升符合门槛的决策到 `docs/adr/NNNN-*.md`，让后续 Agent 读取仓库时能直接看到历史取舍，减少反复推翻旧决策。

## Files

- `skills/taskrail/references/done.md`：第 8 条知识闭环增加 ADR 提升要求
- `skills/taskrail/references/close.md`：第 2 条知识落点增加从 `decisions.md` 提升到仓库 `docs/adr/NNNN-*.md` 的细则
- `skills/taskrail/tests/test_flow_closure_contract.py`：新增 ADR 提升契约守卫测试

## Validation

- `git apply --check --recount skills/taskrail/patches/20261211-170700-close-adr-gate/change.patch`
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
- `git diff --check -- skills/taskrail/references/done.md skills/taskrail/references/close.md skills/taskrail/tests/test_flow_closure_contract.py`
