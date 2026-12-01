# Result

- target: skills/commit-push
- mode: update
- patch: 20261201-163347-fast-context-and-diff-cap
- risk: medium
- status: failed
- applied-at: 2026-12-01T16:34:56+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'` failed (1/28: `test_large_change_never_full_diff_first` 期望字面串 `只对**核心逻辑文件**抽样`)
- privacy check: pass
- mode check: pass

## Notes

`SKILL.md` 第 2 条将「只对**核心逻辑文件**抽样」拆成「只对**核心逻辑文件**（优先跳过测试与生成文件）抽样」，导致已有契约测试 `test_large_change_never_full_diff_first` 失败。已回滚生产文件，将在新 patch 中调整该句语序。
