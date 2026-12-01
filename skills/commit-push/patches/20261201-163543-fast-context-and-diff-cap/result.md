# Result

- target: skills/commit-push
- mode: update
- patch: 20261201-163543-fast-context-and-diff-cap
- risk: medium
- status: applied
- applied-at: 2026-12-01T16:36:33+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'` — 28 tests passed; `python3 -m unittest discover -s tests -p 'test_*.py'` — 22 tests passed; `make check-names` pass; `make check-style` pass (0 warnings)
- privacy check: pass
- mode check: pass

## Notes

首次尝试的 `20261201-163347-fast-context-and-diff-cap` 因语序调整触及旧契约断言失败并已记录回滚；本 patch 调整该句语序后全部通过。
