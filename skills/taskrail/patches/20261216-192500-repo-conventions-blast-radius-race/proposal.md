# 补齐仓库交付规范读取、高爆破半径护栏与并发竞态验证门禁

- target: skills/taskrail
- mode: update
- patch: 20261216-192500-repo-conventions-blast-radius-race
- risk: medium
- status: proposed

## Intent

在 `taskrail` 的 `explore`、`design`、`verify` 三个阶段各补一条轻量通用门禁：
1. `explore.md`：起手先读目标代码仓根目录 `AGENTS.md`/`CLAUDE.md` 中声明的交付物与归档规范（如需求归档目录、测试基线口径）并同步纳入任务判据；
2. `design.md`：涉及报价覆盖、计费、流量放大或批量写入等高爆破半径改动时，显式列出异常放大诱因与代码级硬上限；
3. `verify.md`：涉及共享状态或并发路径的代码改动须对受影响包加跑竞态检测（如 `go test -race`），核心链路验证优先调用真实本地引擎而非手工拼装 mock。

非目标：不新增子阶段、不改动 `SKILL.md` 路由逻辑、不引入项目特例。

## Conflict check

none（与现有 `explore`/`design`/`verify` 职责完全一致，仅前移已反复暴露的返工检查点）。

## Rationale

高返工任务复盘表明，漏读目标仓文档规范、高危改写缺少代码级硬上限、以及跳过真实引擎/竞态测试是提审后返工的三大共性根因；用 3 条单行通用门禁 + 1 个契约测试即可前置拦截，且几乎零常驻上下文成本。

## Files

- `skills/taskrail/references/explore.md`：第 1 条增加读取目标代码仓 `AGENTS.md`/`CLAUDE.md` 交付物与归档规范。
- `skills/taskrail/references/design.md`：第 1 条增加高爆破半径改动的异常放大诱因与代码级硬上限要求。
- `skills/taskrail/references/verify.md`：第 1 条增加共享状态/并发路径竞态检测与优先调用真实本地引擎要求。
- `skills/taskrail/tests/test_delivery_guardrails_contract.py`：新增契约守卫测试。

## Validation

- 应用前：`git apply --check --recount skills/taskrail/patches/20261216-192500-repo-conventions-blast-radius-race/change.patch`
- 应用后：`git diff --check -- skills/taskrail/references skills/taskrail/tests`、`python3 -m unittest discover -s skills/taskrail/tests`、`make check-names`、`make check-style`
