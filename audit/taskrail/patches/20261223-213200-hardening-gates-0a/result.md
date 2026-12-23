# Result

- target: skills/taskrail
- mode: update
- patch: 20261223-213200-hardening-gates-0a
- risk: high
- status: applied
- applied-at: 2026-12-23T21:32:00+08:00

## Validation

- `git apply --check --recount -R`: pass
- `git diff --check`: pass
- 全量测试：29 组 919 passed（含 `taskrail` 227、`taskflow` 84、仓级 `tests/` 41）；`make check-names`、`make check-style`：pass（0 错误、0 告警）
- behavior: `tests/test_behavior_evals.py` 全部 setup 与空跑拦截自检通过；真实模型 `run_behavior_evals.py` 未运行（需显式确认模型调用费用）
- privacy check: pass

## Notes

- `parse_task()` 放宽 frontmatter 键名匹配至 `[a-z0-9_-]+`，修复含数字键名（如 `invalidated_verify_sha256`）读取丢失问题。
- 外部存储后端在修改非空 `criterion` 或 `reopen` 时，须一并写回 `confirmations_reset` 列出的全部文档（含 `reviews/APPROVED.md`）与更新后的 `TASK.md`（含 `invalidated_verify_sha256`）。
- 仓级配套 `tests/test_external_ledger_snapshot.py` 与 `scripts/e2e_cross_repo.py` 随同更新，不在本 skill patch 内。
