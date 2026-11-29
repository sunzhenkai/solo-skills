# 参考 writing-for-agents 优化 agent-docs

- target: skills/agent-docs
- mode: update
- patch: 20261129-230825-writing-for-agents-alignment
- risk: medium
- status: proposed

## Intent

参考 Matt Pocock `writing-for-agents` 方法论，优化 `skills/agent-docs` 的写作、组织与评审准则：

1. 在 `SKILL.md` 统一沉淀双预算（常驻上下文负担 / 人的认知负担）、三层信息阶梯与共置（co-location）、上下文指针与方差 bug、正向表述与前导词、需求强度与具体形状（防过早收尾）、no-op 删除测试以及沉积（sediment）/ 膨胀（sprawl）分治，作为单一真源（SSOT）。
2. 在 `references/skill-authoring.md` 补充 `model-invoked` / `user-invoked`（`disable-model-invocation: true`）、组合边界与路由型 Skill 机制，并在收敛步引入方差 bug 与沉积/膨胀分治。
3. 在 `references/agents-md.md` 补充常驻上下文负担约束、条件指针优先于整段内联、以及防沉积维护检查。
4. 在 `references/review.md` 将发现维度细化至调用模式、指针方差 bug、需求强度与过早收尾、正向表述、共置与沉积/膨胀分治。
5. 在 `tests/test_agent_docs_contract.py` 与 `evals/cases.yaml` 补充守卫断言与评估案例。
6. 非目标：不改变三路径路由（`skill` / `instructions` / `review`）、1 层直链结构、frontmatter 触发条件与 `skill-upgrader` 交接边界。

## Conflict check

none（已核对 `skills/skill-upgrader/SKILL.md`、`README.md` 与 `tests/test_cross_skill_refs.py`：仅修改 `skills/agent-docs/` 内部文件，不引入跨 Skill 相对链接或新增外部依赖，保留全部既有契约测试锚点句）。

## Rationale

原 `agent-docs` 仅在 `SKILL.md` 顺带提及「环境提供 `writing-for-agents` 时用它辅助写作与剪枝」，未将其核心概念内化为可执行门禁与评审判据。将通用核心收口到 `SKILL.md` 作为 SSOT、各 `references/` 只补路径专属细则，可在不增加 `SKILL.md` 体积超限或跨文件重复的前提下，让创建 Skill、编写 `AGENTS.md` 与只读评审三条路径都能直接落地这些准则。

## Files

- `skills/agent-docs/SKILL.md`：更新第 3 步「选择信息落点」与第 4 步「起草与剪枝」为通用准则 SSOT
- `skills/agent-docs/references/skill-authoring.md`：补充 `model-invoked` / `user-invoked`、路由型 Skill 与收敛步分治规则
- `skills/agent-docs/references/agents-md.md`：补充常驻上下文负担、条件指针防方差 bug 与防沉积维护检查
- `skills/agent-docs/references/review.md`：按 `writing-for-agents` 细化发现与路由、执行与完成、信息与维护及仓库指令专项检查
- `skills/agent-docs/tests/test_agent_docs_contract.py`：新增 4 条守卫断言（共 21 条）
- `skills/agent-docs/evals/cases.yaml`：新增 2 条评估案例（共 9 条）

## Validation

- 应用前：`git apply --check --recount skills/agent-docs/patches/20261129-230825-writing-for-agents-alignment/change.patch`
- 应用后：`python3 -m unittest discover -s skills/agent-docs/tests -p "test_*.py" -v`
- 应用后：`python3 -m unittest discover -s tests -p "test_*.py" -v`
- 应用后：`make check-style && make check-names`
- 应用后：`git diff --check -- skills/agent-docs`
