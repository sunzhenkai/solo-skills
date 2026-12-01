# Result

- target: skills/way2cr
- mode: update
- patch: 20261201-170426-probe-mr-builtin-optimize
- risk: medium
- status: failed
- applied-at: 2026-12-01T17:06:10+08:00

## Validation

- `git apply --check --recount`: pass
- `git apply --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'` -> 29 ran, 1 failed (`test_parse_ocr_providers_filters_headers_and_hints`: `- google` 被 `clean.startswith("-")` 误跳过)
- privacy check: pass
- mode check: pass

## Notes

`_parse_ocr_providers` 中 `clean.startswith("-")` 应在剥离行首项目符号之后或仅拦截分隔线，后续由新 patch 修复。
