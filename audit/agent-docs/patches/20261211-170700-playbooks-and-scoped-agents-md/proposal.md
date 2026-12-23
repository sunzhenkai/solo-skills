# Add docs/playbooks convention and selective nested AGENTS.md guidance

- target: skills/agent-docs
- mode: update
- patch: 20261211-170700-playbooks-and-scoped-agents-md
- risk: low
- status: proposed

## Intent

在 `references/agents-md.md` 中明确两项渐进式披露落点：重复操作流程与环境踩坑沉淀到 `docs/playbooks/<topic>.md` 并由根 `AGENTS.md` 条件指针按需加载；局部嵌套 `AGENTS.md` 仅建在有独立边界、特殊运行方式或高频踩坑的模块，不机械为每个子目录创建。

## Conflict check

none。与 `agent-docs` 现有的常驻上下文负担与防沉积（sediment）原则完全一致；与 `project-init` 配套（脚手架同步约定 `docs/playbooks/`）。

## Rationale

把操作手册从根 `AGENTS.md` 拆到条件指针后的 `docs/playbooks/` 既降低常驻 token，又防止踩坑流失；同时明确局部 `AGENTS.md` 按需建设，避免无意义的空壳指令文件随代码腐化。

## Files

- `skills/agent-docs/references/agents-md.md`：补充按需嵌套 `AGENTS.md` 边界与 `docs/playbooks/<topic>.md` 条件指针约定
- `skills/agent-docs/tests/test_agent_docs_contract.py`：新增契约守卫断言

## Validation

- `git apply --check --recount skills/agent-docs/patches/20261211-170700-playbooks-and-scoped-agents-md/change.patch`
- `python3 -m unittest discover -s skills/agent-docs/tests -p 'test_*.py'`
- `git diff --check -- skills/agent-docs/references/agents-md.md skills/agent-docs/tests/test_agent_docs_contract.py`
