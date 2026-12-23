# 批准内容指纹、一键补印迁移命令与 ROADMAP 冻结边界（Phase 0b）

- target: skills/taskrail
- mode: update
- patch: 20261223-213800-approval-fingerprint-0b
- risk: high
- status: proposed

## Intent

1. 在 `task_state.py` 新增确定性内容指纹 `compute_approval_fingerprint()`（UTF-8 / LF / 路径排序 / `sha256:<16hex>`，零 `mtime` 依赖），严格仅覆盖获批方案输入：`criterion`、非 `grill.md` `design/*.md`、`ROADMAP.md`；无 `design/` 的高后果任务仅覆盖 `PLAN.md`「开工前提」的「验收对照」与「出错后果」（排除步骤、勾选态、验证策略与基线，避免 OpenSpec handoff 改指针或 direct 改步骤导致指纹自毁）。
2. 新增子命令 `task_state.py approval-digest <workspace> <task-path> [--stamp]`：只读计算指纹，加 `--stamp` 时在确认 `reviews/APPROVED.md` 当前为有效批准后写入 `- 批准指纹：sha256:...`（拒绝为驳回/草稿/stale 文件补印）。
3. 切换进入 `execute` 时，标准路径 `reviews/APPROVED.md` 必须携带匹配指纹（缺失报 `approval-unstamped` 并给出 `--stamp` 命令指引，失配报指纹失配）；旧迁移路径 `approve/APPROVED.md` 无指纹时保持只读兼容并报 `freshness-unverified`。
4. `reconcile` 在 `execute` 态检测到指纹失配判错并回路由 `approve`；对存量在途 `execute` 任务的无指纹 `reviews/APPROVED.md` 仅报 `approval-unstamped` 告警而不阻断恢复。
5. 同步 `approve.md`、`decompose.md`、`contract.md`、`handoff.md`、`ledger.md`、`templates.md`：明确 `ROADMAP.md` 在 `approve` 前定稿、`decompose` 只建子任务不重写 `ROADMAP.md`，并显式声明 `openspec/changes/` 位于任务目录外、不纳入批准指纹（由文档边界约束）。

非目标：不把 `openspec/changes/` 或本地 git `mtime` 纳入指纹；不在此 patch 内修改仓外外部存储后端适配器。

## Conflict check

叠加于同仓未提交前置 patch `20261223-213200-hardening-gates-0a`，并配套 `skills/taskflow` 同时间戳 patch `20261223-213800-approval-fingerprint-0b`（双脚本共享 `compute_approval_fingerprint()` 与 `preflight_fields()`，确保带引号 `criterion` 与多行 `PLAN.md` 字段位级一致）。

## Rationale

Phase 0a 仅靠 `criterion` 变更/重开标 `stale` 无法拦截“未改判据但私改 `design/*.md` 或 `ROADMAP.md` 后沿用旧 `APPROVED.md`”的缺口；将其拆成独立 Phase 0b 并配一键 `--stamp` 迁移命令与在途告警策略，既闭环新鲜度校验又避免升级断崖。

## Upgrade & Migration Notes

- **受影响范围**：升级后，所有尚待切入 `execute`（或走 OpenSpec handoff）且含 `reviews/APPROVED.md` 但无 `- 批准指纹：` 行的在途任务（含外部存储后端工作区）将触发 `approval-unstamped` 提示。已在 `execute` 的存量任务仅在 `reconcile` 输出告警，不阻断恢复。
- **迁移方法**：确认原批准仍覆盖当前方案后，执行 `python3 <taskrail>/scripts/task_state.py approval-digest <workspace> <task-path> --stamp`（外部后端导出快照补印并回写 `reviews/APPROVED.md`），否则重入 `approve`。

## Files

- skills/taskrail/references/approve.md
- skills/taskrail/references/contract.md
- skills/taskrail/references/decompose.md
- skills/taskrail/references/handoff.md
- skills/taskrail/references/ledger.md
- skills/taskrail/references/templates.md
- skills/taskrail/scripts/task_state.py
- skills/taskrail/tests/test_preflight_contract.py
- skills/taskrail/tests/test_task_state.py

## Validation

- 增量 `change.patch` 反向 `git apply --check --recount -R` 通过（且依次反向 0b → 0a 可完整还原至基线）
- 全仓 29 组单元测试、`make check-names`、`make check-style`、`git diff --check`
