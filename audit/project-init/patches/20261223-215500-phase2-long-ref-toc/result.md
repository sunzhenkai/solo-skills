# Result

- target: skills/project-init
- mode: update
- patch: 20261223-215500-phase2-long-ref-toc
- risk: low
- status: applied
- applied-at: 2026-12-23T21:58:10+08:00

## Validation

- `git apply --check --recount -R`: pass（含全部多阶段补丁链连续反向还原至 `HEAD` 字节一致）
- `git diff --check`: pass
- 全量测试：29 组 928 passed（6 skipped，含仓级 `tests/` 42、`tests/test_behavior_evals.py` 覆盖 9 个 skill 共 35 条用例）
- `make check-names`、`make check-style`: pass（0 错误、0 告警）
- privacy check: pass（0 敏感词与本机路径命中）

## Notes

- 为 `references/frontend.md`（332 行）与 `references/python-api.md`（310 行）补顶部紧凑目录；`skills/project-init/tests` 12 passed。
