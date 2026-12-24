# Result

- target: skills/skill-upgrader
- mode: update
- patch: 20261223-195531-test-before-apply
- risk: medium
- status: applied
- applied-at: 2026-12-23T20:45:47+08:00

## Validation

- `git apply --check --recount`: pass（应用前正向校验）
- `git diff --check`: pass（含临时索引核对新增文件）
- draft tests: `python3 -m pytest skills tests -q` 906 passed, 3 skipped, 37 subtests passed。`make check-names check-style` 和行为评测通过。
- target tests: `python3 -m pytest skills/skill-upgrader/tests tests/test_behavior_evals.py -q` 22 passed, 21 subtests passed。
- 组合复验：`python3 -m pytest skills tests -q -rs` 912 passed, 37 subtests passed。`make check-names check-style` 通过，0 条告警。
- behavior: `python3 scripts/run_behavior_evals.py --agent claude --skill skill-upgrader` 1/1 通过
- privacy check: pass
- mode check: pass

## Notes

应用后 7 个文件与草稿一致。组合复验通过环境变量指定已有的运行配置和 axe-core，覆盖草稿阶段跳过的 3 项。
