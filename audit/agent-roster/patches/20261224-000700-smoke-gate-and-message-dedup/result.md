# Result

- target: skills/agent-roster
- mode: update
- patch: 20261224-000700-smoke-gate-and-message-dedup
- risk: low
- status: applied
- applied-at: 2026-12-24T00:08:47+08:00

## Validation

- `git apply --check --recount`: pass（反向 `git apply --check --recount -R`: pass）
- `git diff --check -- skills/agent-roster`: pass
- target tests: `make test` 全仓 29 组 943 passed（6 skipped，24.12s），含 `skills/agent-roster/tests` 53 passed
- live verification: 目标禁用模型 `smoke_gate.py` 返回 `verdict: required`（RC=1），合法已冒烟模型返回 `verdict: skip`（RC=0）；同 `messageId` 重放冒烟 run `run_status.py` 返回 `state: done`（`final_text: 2B`），`collect_handoff.final_text` 返回 `'ok'`
- `make check-names`、`make check-style`: pass（0 错误、0 告警）
- privacy check: pass
- mode check: pass

## Notes

- `smoke_gate.py` 新增 `model_mentioned_as_target()`，仅在 Trace 头部 `Model:` 行内做词边界匹配；`extract_final_text()` 与 `collect_handoff.final_text()` 共用同 `messageId` 跨 `usage_update` 完整重放去重逻辑。
