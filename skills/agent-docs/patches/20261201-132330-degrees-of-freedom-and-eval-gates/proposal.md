# 补齐自由度匹配、失败模式驱动与隐蔽反模式检查

- target: skills/agent-docs
- mode: update
- patch: 20261201-132330-degrees-of-freedom-and-eval-gates
- risk: medium
- status: proposed

## Intent

结合 Anthropic Skill Authoring Best Practices 与 Matt Pocock 失败模式诊断方法，在 `skills/agent-docs` 中补齐 4 项尚缺的写作与评审准则：

1. **自由度匹配与防单案例过拟合**：按高/中/低自由度匹配任务——开放或变体多的任务只锁目标状态、完成门与按现场动态裁剪规则，不把单次具体案例的步骤写死成固定流水线；仅脆弱/不可逆操作锁精确步骤或脚本。
2. **失败模式驱动**：写或改指令前先识别裸模型的真实失败模式，每条新增约束对应具体失败，避免凭想象堆防呆。
3. **验证-自修反馈闭环与脚本边界**：生成/改动类流程优先设计「产出 → 校验 → 报错自修 → 复验」闭环；配套脚本可直接执行并自行处理明确报错与边界，不甩锅给模型猜源码。
4. **高频隐蔽反模式**：清查时效硬编码（日期/旧版本分界）、同文档术语漂移与无唯一默认项的选项过载。

非目标：不改变三路径路由（`skill` / `instructions` / `review`）、1 层直链结构、frontmatter 触发条件与 `skill-upgrader` 交接边界。

## Conflict check

none（仅修改 `skills/agent-docs/` 内部文件，不引入跨 Skill 相对链接或新增外部依赖，保留全部既有契约测试锚点句）。

## Rationale

既有 `agent-docs` 已吸收 `writing-for-agents` 的双预算、指针方差 bug、沉积/膨胀分治等原则，但在 `review.md` 与 `skill-authoring.md` 中仍缺少「防单案例步骤写死（自由度错配）」「失败模式先于写规则」「校验-自修回路与脚本自处理边界」及「时效/术语/无默认多选反模式」的可执行判据。将通用核心收口到 `SKILL.md` SSOT、在 `skill-authoring.md` 与 `review.md` 补齐路径细则，并用契约测试与 eval 案例守卫，可直接拦截这类高频缺陷。

## Files

- `skills/agent-docs/SKILL.md`：在「4. 起草与剪枝」补充自由度匹配、失败模式驱动、校验闭环与术语/时效/默认项准则
- `skills/agent-docs/references/skill-authoring.md`：补充基线失败模式、脚本自处理边界、高/中/低自由度与校验自修闭环规则
- `skills/agent-docs/references/review.md`：在「执行与完成」「信息与维护」补充自由度匹配/防过拟合、校验闭环与脚本边界、隐蔽反模式检查项
- `skills/agent-docs/tests/test_agent_docs_contract.py`：补充新准则守卫断言
- `skills/agent-docs/evals/cases.yaml`：补充单案例过拟合与隐蔽反模式评审案例

## Validation

- 应用前：`git apply --check --recount skills/agent-docs/patches/20261201-132330-degrees-of-freedom-and-eval-gates/change.patch`
- 应用后：`python3 -m unittest discover -s skills/agent-docs/tests -p "test_*.py" -v`
- 应用后：`python3 -m unittest discover -s tests -p "test_*.py" -v`
- 应用后：`make check-style && make check-names`
- 应用后：`git diff --check -- skills/agent-docs`
