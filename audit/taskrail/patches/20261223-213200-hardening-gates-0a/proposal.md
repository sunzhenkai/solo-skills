# 门禁漏洞加固、批准与完成协议收口及核心方案升级（Phase 0a）

- target: skills/taskrail
- mode: update
- patch: 20261223-213200-hardening-gates-0a
- risk: high
- status: proposed

## Intent

1. 批准判定改用精确状态白名单，分离「结论」与「状态/结果」行以防冲突漏判或误杀辅助评审结果；`reviews/APPROVED.md` 存在即唯一生效，不再回退旧 `approve/APPROVED.md`；统一触发真源，存在 `design/*.md`（`grill.md` 除外）、出错后果为高或已有批准文件时禁止 `not-required` 跳过；子任务继承父批准时核对父 `ROADMAP.md` 对应行子判据。
2. `criterion` 变更或 `reopen` 时同步将旧批准标为 `stale` 并写入 `confirmations_reset`，在 `TASK.md` 写入 `invalidated_verify_sha256` 阻止旧 `SUMMARY.md` 直接复用（不改写用户 `SUMMARY.md`），禁止同次置 `done` 或维持 `execute`/`verify`/`close`，并自动回退已处 `execute`/`verify`/`close` 的任务。
3. 收紧 `done` / `archive` 门禁：`SUMMARY.md` 最后一个验证节须包含具体验证动作与实测通过结果（剥离零计数短语后再拦未运行/失败词）；`open_questions()` 支持表格反引号、有序/无序列表及格式兜底；`reviews/*.md` 按 `## 处置记录` 表格列名精确解析高优 `RF-n`（拦截 `open`/`fixed-pending-recheck`/缺依据/`goal` 模式 `accepted-recorded` 及未入表高优项）。
4. 修正 `reconcile()`：复用完整 `done` 门禁；父任务子任务全 `done` 仅在 `active` 且 `current_ref in {"decompose", "execute", "null"}` 时推荐 `verify`（不覆盖主动重入、`close` 或 `blocked`）；在 `execute` 态检测到已知批准/确认失效时判错并回路由（同步修订 `contract.md`）；输出热文件 6KB/8KB 软预算 `warnings`。
5. 防误杀收紧 `UNPROVEN`（仅拦明确未证状态词，不拦通用名词）与 `carried_with_reason()`（拦敷衍占位词，放行具体短理由）；同步升级 `design.md`（基线权衡、适用性灰度/可观测与六维非功能边界）、`plan.md`（`Review Focus` 与项目级硬约束源头）、`router.md`（Re-plan 原则与下游失效对照）与 `ledger.md`（外部存储后端 `criterion`/重开快照回写）；新增 3 条门禁 `behavior.json` 用例。

非目标：本批不强制 `APPROVED.md` 内容指纹（留至 Phase 0b 随一键迁移命令独立落地，避免卡死存量在途任务）；不新增 `record_evidence.py`；不改动 `confirm-protocol.md`（保持 `< 4000 B` 薄契约）。

## Conflict check

配套 `skills/taskflow` 同时间戳 patch `20261223-213200-hardening-handoff-0a`：双脚本共享精确批准判定、`not-required` 触发真源、父 `ROADMAP.md` 覆盖核对及 `unquote_scalar()` 标量解码。`confirm-protocol.md` 未改动（维持 3,977 B < 4,000 B），旧 `examples/minimal-webui` 回归基线原样保留。

## Rationale

既有门禁存在 6 类真实绕过面（黑名单批准放行草稿/条件通过、`not-required` 覆盖已有驳回文件或 `design/`、判据变更不失效旧批准与旧总结、单句空话及未闭合 `RF-n`/未决 `U-n` 可标 `done`、`reconcile` 误回退 `close`/`blocked`/主动重入父任务、`UNPROVEN`/`carried_with_reason` 过宽或易误杀），且经过独立异源评审与正则反例集复核后定稿为 0a/0b 分批收敛方案。

## Files

- skills/taskrail/evals/behavior.json
- skills/taskrail/references/approve.md
- skills/taskrail/references/close.md
- skills/taskrail/references/contract.md
- skills/taskrail/references/decompose.md
- skills/taskrail/references/design.md
- skills/taskrail/references/done.md
- skills/taskrail/references/handoff.md
- skills/taskrail/references/ledger.md
- skills/taskrail/references/plan.md
- skills/taskrail/references/review.md
- skills/taskrail/references/router.md
- skills/taskrail/references/templates.md
- skills/taskrail/scripts/task_state.py
- skills/taskrail/tests/test_preflight_contract.py
- skills/taskrail/tests/test_task_state.py

## Validation

- `git apply --check --recount -R` 反向补丁校验
- 全仓 29 组单元测试、`make check-names`、`make check-style`、`git diff --check`
- CI frontmatter lint 复核与公开仓隐私自查
