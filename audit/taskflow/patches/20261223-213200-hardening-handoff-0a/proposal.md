# OpenSpec 入口门同步精确批准、not-required 边界与 gate_bypass 收紧（Phase 0a）

- target: skills/taskflow
- mode: update
- patch: 20261223-213200-hardening-handoff-0a
- risk: medium
- status: proposed

## Intent

1. `check_handoff.py` 同步 `task_state.py` 的精确状态批准白名单、`reviews/APPROVED.md` 唯一生效优先级、`unquote_scalar()` 带引号标量解码与父 `ROADMAP.md` 子判据覆盖核对。
2. 收紧 `not-required`：存在 `design/*.md`（`grill.md` 除外）、`PLAN.md` 出错后果为高或已有批准文件时禁止用 `not-required` 跳过。
3. 保留并收紧 `gate_bypass`：正则要求 `[YYYY-MM-DD ]user-confirmed: <不少于4字的用户原话>`（拒掉 `not-user-confirmed` 等近似串），返回 `"bypassed": true` 并输出 `BYPASS` 以区别完整 `PASS`。

非目标：本批不强制 `APPROVED.md` 内容指纹（留至 Phase 0b 随 `taskrail` 同步落地）；旧 `status: handed-off` 与 `approve/APPROVED.md` 迁移路径保持兼容。

## Conflict check

配套 `skills/taskrail` 同时间戳 patch `20261223-213200-hardening-gates-0a`：双 skill 各自独立安装，不互相 import，两处 `approval_granted()` 与 `unquote_scalar()` 保持同名同规则。

## Rationale

原 `check_handoff.py` 的 `approval_granted()` 黑名单会放行草稿/条件通过，`not-required` 会覆盖已有驳回文件及 `design/`，`gate_bypass` 子串匹配接受 `not-user-confirmed`，`parse_meta()` 对带转义引号的 `criterion` 解析与 `task_state.py` 不一致。

## Files

- skills/taskflow/SKILL.md
- skills/taskflow/scripts/check_handoff.py
- skills/taskflow/tests/test_check_handoff.py

## Validation

- `git apply --check --recount -R` 反向补丁校验
- 全仓 29 组单元测试（含 `skills/taskflow/tests` 84 项与 `test_e2e_handoff_flow.py`）、`make check-names`、`make check-style`
