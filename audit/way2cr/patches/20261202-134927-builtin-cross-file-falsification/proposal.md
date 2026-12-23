# 强化 builtin 默认隔离视角、跨文件论据证伪与 No findings 门禁

- target: skills/way2cr
- mode: update
- patch: 20261202-134927-builtin-cross-file-falsification
- risk: medium
- status: proposed

## Intent

消除 `builtin` 审查在同会话作者视角与 MR 场景下的浅扫盲区，提升跨文件状态退化、守卫顺序与可观测性归因缺陷的检出率，同时保持高信噪比与 `scripts/reviewctl.py` 兼容：
1. 将 `builtin` 的「只读 subagent / 干净上下文」升级为默认隔离策略（尤其同会话刚改完代码或 MR/PR 模式），明确审查立场为**证伪假设**。
2. 在 `references/builtin-review.md` 与 `references/mr-mode.md` 新增强制的「跨文件核验与论据证伪」步骤：提取 MR 描述、Review Guide 与关键注释中的兜底声明和前提假设，定位 diff 之外真实源码逐条证伪；对进程级一次性标志、缓存、限频/抑制等持久化状态反查运行期写入/刷新/清空/恢复路径。
3. 补齐七维审查清单盲区：不可逆状态变更早于前置守卫/判空、单测以 `nil`/简化 mock 掩盖顺序缺陷、降频/抑制的信号丢失与首条触发日志的 oncall 归因失真。
4. 建立 `No findings.` 防浅扫门禁：须完成跨文件与论据核验后才允许输出空 `comments`，并在 `warnings` 中以 `[verified]` 列出带 `file:line` 的核验清单；不放宽纯风格/历史债过滤。

## Conflict check

none

## Rationale

- 同会话上下文容易沿用作者实现记忆将有缺陷的假设合理化，默认隔离只读 subagent 配合证伪立场可切断记忆偏差。
- 仅审 diff 无法识别“兜底指标仅启动期写入”“动态刷新清空缓存后一次性日志永久静默”等跨文件生命周期退化，必须将跨文件源码核验与论据证伪设为强制门禁。
- 复用现有 `result.json` 的 `warnings` 字段承载已核验清单，无需改动 `scripts/reviewctl.py` 即可在 `review.md` 与 `render --format full` 中完整呈现。

## Files

- `skills/way2cr/SKILL.md`：第 2/3 步升级 `builtin` 默认派只读 subagent 与证伪视角，第 4 步补 `No findings.` 核验门禁提示，并保持 `<= 7800 B`
- `skills/way2cr/references/builtin-review.md`：重写第 1 节默认隔离与证伪立场，新增第 4 节跨文件核验与论据证伪，补齐七维清单盲区与 `No findings.` 门禁
- `skills/way2cr/references/mr-mode.md`：`gh pr view` 补 `body`，明确提取兜底声明与前提假设交由审查引擎逐条证伪，并指定 `builtin` 默认派只读 subagent
- `skills/way2cr/evals/cases.yaml`：新增 3 条通用 eval 用例覆盖隔离证伪、跨文件状态生命周期与 `No findings.` 门禁
- `skills/way2cr/tests/test_skill_contract.py`：补齐新增机制的正向文本契约断言

## Validation

- `git apply --check --recount skills/way2cr/patches/20261202-134927-builtin-cross-file-falsification/change.patch`
- `git diff --check -- skills/way2cr/SKILL.md skills/way2cr/references skills/way2cr/evals skills/way2cr/tests`
- `make check-names && make check-style`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
