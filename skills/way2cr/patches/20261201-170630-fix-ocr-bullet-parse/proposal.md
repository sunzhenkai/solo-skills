# 修复 _parse_ocr_providers 对行首项目符号的误过滤

- target: skills/way2cr
- mode: update
- patch: 20261201-170630-fix-ocr-bullet-parse
- risk: low
- status: proposed

## Intent

修复 `_parse_ocr_providers` 将 `- <provider>` 列表项误判为分隔线跳过的问题：仅跳过纯分隔线（如 `---`）和注释/框线，保留 `- <provider>` 列表项。

## Conflict check

none

## Rationale

`test_parse_ocr_providers_filters_headers_and_hints` 捕获到 `- google` 被 `clean.startswith("-")` 提前跳过；收窄分隔线判断即可恢复支持。

## Files

- `skills/way2cr/scripts/reviewctl.py`：调整 `_parse_ocr_providers` 分隔线判断条件，避免误伤 `- <provider>` 项目符号行

## Validation

- `git apply --check --recount skills/way2cr/patches/20261201-170630-fix-ocr-bullet-parse/change.patch`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
