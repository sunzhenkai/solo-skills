# 一轮审查和测试各只做一遍

- target: skills/way2cr
- mode: update
- patch: 20261223-160104-single-pass-review
- risk: medium
- status: proposed

## Intent

subagent 完整审查，主流程只复核候选或抽查核验清单；`test-mr` 由主流程后台跑一次；跨仓源码先查本地再访问外网。非目标：隔离视角、证伪、证据门、`No findings.` 门禁、超时与 `--scope all` 均不变。

## Conflict check

none

## Rationale

一次 2 个文件的 MR 审查用了约 22 分钟：主流程与 subagent 各审一遍、各跑一遍测试，subagent 136 次工具调用中 62 次为外部工具。同组测试单跑冷编译 40 秒、热缓存 11 秒，当时两边分别为 417 秒和 300 秒超时。验效：同一 MR 重跑，总耗时明显下降且核验清单不减少。

## Files

- `skills/way2cr/references/builtin-review.md`：第 1、6、7 节
- `skills/way2cr/references/mr-mode.md`：第 8 步执行方
- `skills/way2cr/evals/cases.yaml`：更新 `builtin-review-speed-budget`
- `skills/way2cr/tests/`：对应守卫断言

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
