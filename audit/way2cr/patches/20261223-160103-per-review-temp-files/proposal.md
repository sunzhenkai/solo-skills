# 临时文件按单次审查隔离

- target: skills/way2cr
- mode: update
- patch: 20261223-160103-per-review-temp-files
- risk: medium
- status: proposed

## Intent

临时文件统一命名为 `/tmp/way2cr-<key>-*`，清理时只删本轮 `<key>` 的文件。

## Conflict check

none

## Rationale

固定文件名加 `/tmp/way2cr-*` 通配清理，会覆盖或误删另一个 MR 尚未发布的结果与评论草稿。验效：文档中的临时路径都带 `<key>`，由契约测试守住。

## Files

- `skills/way2cr/SKILL.md`：命名规则
- `skills/way2cr/references/`：替换全部固定路径
- `skills/way2cr/tests/`：扫描临时路径

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
