# OpenSpec 入口门同步批准内容指纹校验（Phase 0b）

- target: skills/taskflow
- mode: update
- patch: 20261223-213800-approval-fingerprint-0b
- risk: medium
- status: proposed

## Intent

1. 在 `check_handoff.py` 同步 `task_state.py` 的 `preflight_fields()` 与 `compute_approval_fingerprint()`，保证带引号 `criterion` 与多行 `PLAN.md` 开工前提在双脚本计算位级一致的 `sha256:<16hex>` 批准指纹。
2. 标准路径 `reviews/APPROVED.md` 缺指纹报 `approval-unstamped`（附 `task_state.py approval-digest ... --stamp` 补印命令），指纹失配或存在多条冲突指纹阻断 handoff；旧路径 `approve/APPROVED.md` 无指纹时保留只读兼容并输出 `freshness-unverified` 告警。

非目标：不把 `PLAN.md` 步骤/验证/基线或 `openspec/changes/` 纳入指纹，确保 OpenSpec handoff 将 `PLAN.md` 步骤替换为 driver 指针时不触发指纹失效。

## Conflict check

叠加于同仓未提交前置 patch `20261223-213200-hardening-handoff-0a`，配套 `skills/taskrail` 同时间戳 patch `20261223-213800-approval-fingerprint-0b`。旧 `examples/minimal-webui`（`approve/APPROVED.md`）回归测试原样通过。

## Rationale

防止在 `approve` 之后修改 `design/*.md`、`ROADMAP.md` 或高后果 `PLAN.md` 的验收对照/出错后果，却继续凭旧 `reviews/APPROVED.md` 通过 OpenSpec 入口门建 driver。

## Files

- skills/taskflow/scripts/check_handoff.py
- skills/taskflow/tests/test_check_handoff.py

## Validation

- 增量 `change.patch` 反向 `git apply --check --recount -R` 通过
- 全仓 29 组单元测试（含 `skills/taskflow/tests` 87 项、跨脚本共享指纹向量与 `test_e2e_handoff_flow.py`）、`make check-names`、`make check-style`
