# Result

- target: skills/taskrail
- mode: update
- patch: 20261223-213800-approval-fingerprint-0b
- risk: high
- status: applied
- applied-at: 2026-12-23T21:38:00+08:00

## Validation

- `git apply --check --recount -R`: pass（增量 0b 补丁反向可应用，且 0b → 0a 连续反向还原至 `HEAD` 验证通过）
- `git diff --check`: pass
- 全量测试：29 组 924 passed（含 `taskrail` 228、`taskflow` 87、仓级 `tests/` 42）；`make check-names`、`make check-style`：pass（0 错误、0 告警）
- behavior: `tests/test_behavior_evals.py` 结构与 setup 自检通过；真实模型 `run_behavior_evals.py` 未运行
- privacy check: pass

## Notes

- 仓级配套 `tests/test_external_ledger_snapshot.py` 新增跨快照逆序落盘指纹一致性测试，不在本 skill patch 内。
- 仓外外部存储后端适配器（若独立封装门禁调用）需在合入后同步支持 `criterion` 修改快照回写与 `approval-digest --stamp` 迁移指引。
