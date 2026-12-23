# MR 模式从被审版本读取项目底线文件

- target: skills/way2cr
- mode: update
- patch: 20261223-160101-guidelines-from-reviewed-ref
- risk: medium
- status: proposed

## Intent

`preview --mode range` 与 `prepare-mr` 返回的 `guidelines` 改为按被审 ref 列出，不再看本地工作区。非目标：`uncommitted`、`default-branch`、`commit` 模式不变。

## Conflict check

none

## Rationale

本地仓停在旧提交时，MR HEAD 上已有的 `AGENTS.md` 会漏报为无底线文件，审查缺少最高优先级检查项。验效：底线文件只存在于 MR HEAD 时，`prepare-mr` 能列出它。

## Files

- `skills/way2cr/scripts/reviewctl.py`：`detect_guidelines` 支持 ref
- `skills/way2cr/references/builtin-review.md`：第 2 节读取方式
- `skills/way2cr/tests/`：覆盖仅 MR HEAD 有 `AGENTS.md`

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
