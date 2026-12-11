# 聚焦把事情做完：剥离复盘与知识库写入，补全交付与清理盲点

- target: skills/session-wrap
- mode: update
- patch: 20261211-104500-focus-delivery-and-close-blindspots
- risk: high
- status: proposed

## Intent

将 `session-wrap` 彻底聚焦到「把事情做完并可放手」的交付闭环：
1. 剥离 `references/detour-review.md`、`references/process-review.md` 与 `plan-synthesis.md` 的知识沉淀/写知识库路由，仅保留轻量交接提示（交给 `way2better` 或工作区专门的记忆/知识收尾流程）。
2. 补齐四项高频交付盲点：
   - 完成度裁决新增「验收时效核对」（最后一次改动、冲突解决或合并后须重跑验收，改动前旧验证作废）；
   - 升级「非代码与生效闭环」（核对上游/SSOT 改动是否已应用、重装、重载或同步生效，以及关联仓/索引/单据与对外回复到位）；
   - 补全现场清理范围（散落临时产物/备份目录、后台进程/隧道/定时任务、已推远端已合入临时分支）；
   - 明确第二轮多动作逐项终态回执（区分已完成 / 失败或阻断 / 按确认暂未做）。

非目标：不改动兄弟 skill（`trouble-grill`、`way2fix`、`taskrail`、`wiki-data`），相关旧表述留作独立待确认同步清单。

## Conflict check

- 已核对 `tests/test_cross_skill_refs.py`：无其他 skill 使用相对链接或文件锚点指向 `detour-review.md` 或 `process-review.md`。
- 兄弟 skill（`trouble-grill/references/persistence.md`、`way2fix/SKILL.md`、`taskrail/references/close.md`、`wiki-data/references/ingest.md`）存在「弯路复盘」纯文字提及，本轮不越权修改，交付时列出待同步清单由用户决策。

## Rationale

`session-wrap` 兼顾交付收尾与复盘/写知识库会稀释主线焦点，并与专门的复盘提效（`way2better`）或记忆收尾流程职责重叠；剥离后主文更精炼，同时把真实使用中反复漏检的验收时效、SSOT 生效、临时产物/远端分支清理与逐项回执纳入硬核对。

## Files

- `skills/session-wrap/SKILL.md`：聚焦交付定位，移除复盘与写知识库入口，补齐验收时效、非代码与生效闭环、临时产物/远端分支清理与逐项终态回执。
- `skills/session-wrap/references/detour-review.md`：删除（移交专门复盘/记忆收尾流程）。
- `skills/session-wrap/references/process-review.md`：删除（移交专门复盘提效流程）。
- `skills/session-wrap/references/branch-merge.md`：补全已推远端已合入临时分支的清理核对与确认落地。
- `skills/session-wrap/references/incomplete-abort.md`：清理范围补齐临时产物/备份与后台进程/隧道，将写知识库改为轻量交接提示。
- `skills/session-wrap/references/plan-synthesis.md`：更新动作分级、依赖排序与反例；将 §4 改为与复盘/知识沉淀的边界说明（只提示、不越界）。
- `skills/session-wrap/tests/test_session_wrap_contract.py`：移除已剥离能力的旧断言，新增聚焦交付与四大盲点的契约守卫。
- `skills/session-wrap/evals/cases.yaml`：替换已剥离复盘案例，补齐新盲点验证案例。

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261211-104500-focus-delivery-and-close-blindspots/change.patch`
- `git diff --check -- skills/session-wrap`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
