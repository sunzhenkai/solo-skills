# Result

- target: skills/way2cr
- mode: update
- patch: 20261201-170630-fix-ocr-bullet-parse
- risk: low
- status: applied
- applied-at: 2026-12-01T17:06:40+08:00

## Validation

- `git apply --check --recount`: pass
- `git apply --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'` -> 29 passed
- repo tests: `python3 -m unittest discover -s tests -p 'test_*.py'` -> 22 ran (skipped=1), OK
- `make check-names && make check-style`: pass (0 warnings)
- `reviewctl.py probe`: elapsed=0.047s (< 2s)
- privacy check: pass
- mode check: pass

## Notes

修复 `_parse_ocr_providers` 对 `- <provider>` 列表项的误跳过，连同前置 patch `20261201-170426-probe-mr-builtin-optimize` 的全部改动一并验证通过。
