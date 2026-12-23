# 收紧 retry_check.py：拦阻 failed / stuck / init-error 同端点盲目重试

- target: skills/agent-roster
- mode: update
- patch: 20261223-234600-retry-check-non-retryable
- risk: low
- status: proposed

## Intent

1. `scripts/retry_check.py`：将可重发状态集合 `RETRYABLE_STATES` 收窄为 `{"truncated", "timed-out", "cancelled"}`（仅允许「起来了但没跑完」的受控重发），把 `failed` / `stuck` / `init-error` 划入 `NON_RETRYABLE_STATES`，输出 `verdict: retry-blocked` 并附带报错摘要与「先 L1/L2 探测或换候选」提示。
2. `tests/test_scripts_reliability.py`：补齐 `usageLimitExceeded`（`failed`）与 `stuck` 返回 `retry-blocked`、`truncated` 返回 `retry-allowed` 的端到端回归测试。

非目标：不修改 `run_status.py` 状态分类定义，不改动 `SKILL.md` 与 `gate_lines.txt`。

## Conflict check

无冲突；保留 `FAILED_STATES` 别名指向 `RETRYABLE_STATES`，与 `SKILL.md`「受派方没起来不要重试同一 Endpoint」契约完全对齐。

## Rationale

实测在 Codex 触发 `usageLimitExceeded` 归类为 `failed` 后，`retry_check.py` 仍返回 `verdict: retry-allowed`，与 `SKILL.md` 及 `run_status.py` 行动指引自相矛盾。

## Files

- skills/agent-roster/scripts/retry_check.py
- skills/agent-roster/tests/test_scripts_reliability.py

## Validation

- `scripts/make_audit_patch.py` 反向 `git apply --check --recount -R` 通过
- `make test` 全仓 29 组并发测试、`make check-names`、`make check-style`、`git diff --check`
