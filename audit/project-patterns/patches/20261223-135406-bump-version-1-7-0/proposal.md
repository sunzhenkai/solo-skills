# 补升版本到 1.7.0

- target: skills/project-patterns
- mode: update
- patch: 20261223-135406-bump-version-1-7-0
- risk: low
- status: proposed

## Intent

上一轮为 agent 数据接入卡新增了 `/skill.md` 部署要求，但未升版。

## Conflict check

none

## Rationale

消费方按 `version` 判断是否需要更新；新增要求属 minor。

## Files

- skills/project-patterns/SKILL.md

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- 未设行为案例
