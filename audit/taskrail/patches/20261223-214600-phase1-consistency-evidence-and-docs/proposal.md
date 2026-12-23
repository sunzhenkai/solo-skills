# 跨子任务契约一致性、确定性验证证据记录器、结构对齐与行为评测扩充（Phase 1）

- target: skills/taskrail
- mode: update
- patch: 20261223-214600-phase1-consistency-evidence-and-docs
- risk: medium
- status: proposed

## Intent

1. `references/decompose.md`：在「契约先打通」与完成门补齐跨子任务接口一致性核对（函数/路由签名、字段名、类型、枚举值、错误码在父 `design/` 冻结并核对生产方与消费方一致）以及子任务对父任务硬约束源头的引用检查。
2. `references/verify.md`：新增精简版 `taskrail` 常见逃逸借口与正确做法表（6 行正向动宾对照，控禁令词密度 0 告警），并登记可选确定性证据记录器 `scripts/record_evidence.py`。
3. 新增可选工具 `scripts/record_evidence.py`（仅 Python 3 标准库，暂不接入硬 `done` 门）与单元测试 `tests/test_record_evidence.py`：`run` 实际执行验证命令并落盘 `output_sha256` 及完整工作树内容指纹（`HEAD` + staged/unstaged `tracked_diff_sha256` + 非忽略 `untracked_manifest_sha256`），解决脏树再编辑漏检；`check` 在无 `--worktree` 且无 `--expected-fingerprint` 时显式报 `freshness: "unverified"` 与 `ok: false`，绝不降级宣称完整通过。
4. 文档结构与长文件可读性对齐：为 `references/contract.md`（145+ 行）与 `references/templates.md`（145+ 行）顶部加紧凑 TOC；将 `references/intent.md` 整理为「八节统一契约」（保留 `## 覆盖清单` 与全部既有锚点），并将 `intent`、`review` 纳入 `tests/test_explore_contract.py` 的 `ROUTED` 校验。
5. 扩充 `evals/behavior.json`（从 6 条增至 10 条）：补齐 `design` 基线权衡与最小可观测信号、`grill` 前沿批量提问、`decompose` 契约先打通与签名一致、执行中关键前提被推翻触发 Re-plan 4 条行为用例。

非目标：不把 `record_evidence.py` 接入 `task_state.py` 硬 `done` 门；不改动 `project-patterns` 的 `version` 或全仓顶层 `id:`；不改动 `confirm-protocol.md`。

## Conflict check

叠加于同仓未提交前置 patch `20261223-213200-hardening-gates-0a` 与 `20261223-213800-approval-fingerprint-0b`；`intent.md` 保留 `check_output_style.py` 所需的 `## 覆盖清单` 与既有契约测试锚点；`record_evidence.py` 按 `schema: taskrail.evidence.v1` 过滤证据文件，不干扰 `ui_evidence_check.py` 的 `report.json`。

## Rationale

补齐 Phase 0a/0b 之后剩余的高 ROI 方案设计、跨子任务一致性与确定性证据短板，并将 `taskrail` 行为评测从 3 条扩展到 10 条（覆盖门禁 + 核心动态路由）。

## Files

- skills/taskrail/evals/behavior.json
- skills/taskrail/references/contract.md
- skills/taskrail/references/decompose.md
- skills/taskrail/references/intent.md
- skills/taskrail/references/templates.md
- skills/taskrail/references/verify.md
- skills/taskrail/scripts/record_evidence.py
- skills/taskrail/tests/test_explore_contract.py
- skills/taskrail/tests/test_preflight_contract.py
- skills/taskrail/tests/test_record_evidence.py

## Validation

- 增量 `change.patch` 反向 `git apply --check --recount -R` 通过（且 1 → 0b → 0a 连续反向还原至 `HEAD` 通过）
- 全仓 29 组单元测试、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
