# Result

- target: skills/agent-roster
- mode: update
- patch: 20261223-215500-phase2-description-and-behavior-evals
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

- 补齐 `description` 正向 WHEN 触发句（`SKILL.md` 7,682 B <= 7,700 B）与 3 条宿主无关行为用例；`skills/agent-roster/tests` 49 passed，`tests/test_behavior_evals.py` 3 条用例空跑拦截自检通过；真实模型 `run_behavior_evals.py` 未运行。
