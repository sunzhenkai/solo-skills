# Result

- target: skills/agent-roster
- mode: update
- patch: 20261223-234600-retry-check-non-retryable
- risk: low
- status: applied
- applied-at: 2026-12-23T23:47:00+08:00

## Validation

- `scripts/make_audit_patch.py` / `git apply --check --recount -R`: pass
- `git diff --check`: pass
- 全量测试：`make test` 29 组 940 passed（6 skipped，24.65s），含 `skills/agent-roster/tests` 50 passed
- 实测回归：对真实配额耗尽（`usageLimitExceeded`）run 目录执行 `retry_check.py` 返回 `verdict: retry-blocked`（exit 1）
- `make check-names`、`make check-style`: pass（0 错误、0 告警）
- privacy check: pass

## Notes

- `RETRYABLE_STATES` 现仅包含 `truncated` / `timed-out` / `cancelled`；`failed` / `stuck` / `init-error` 统一归入 `NON_RETRYABLE_STATES` 并返回 `retry-blocked`。
