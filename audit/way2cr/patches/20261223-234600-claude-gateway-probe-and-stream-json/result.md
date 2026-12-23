# Result

- target: skills/way2cr
- mode: update
- patch: 20261223-234600-claude-gateway-probe-and-stream-json
- risk: low
- status: applied
- applied-at: 2026-12-23T23:47:00+08:00

## Validation

- `scripts/make_audit_patch.py` / `git apply --check --recount -R`: pass
- `git diff --check`: pass
- 全量测试：`make test` 29 组 940 passed（6 skipped，24.65s），含 `skills/way2cr/tests` 56 passed
- 实测回归：自定义网关环境下 `reviewctl.py probe --engine claude` 返回 `gateway_probed: true`、`models_source: "gateway+config"` 及 `live_models`，不泄露 token
- `make check-names`、`make check-style`: pass（0 错误、0 告警）
- privacy check: pass

## Notes

- `references/external-agents.md` 已同步补充自定义网关 `live_models` 探测与大 diff `--output-format stream-json --verbose` 流式心跳指引。
