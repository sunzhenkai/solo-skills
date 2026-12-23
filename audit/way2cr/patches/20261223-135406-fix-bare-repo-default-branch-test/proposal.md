# 测试裸仓显式使用 main

- target: skills/way2cr
- mode: update
- patch: 20261223-135406-fix-bare-repo-default-branch-test
- risk: low
- status: proposed

## Intent

`test_prepare_mr_…` 的裸仓用 `git init --bare -b main`。非目标：不改生产脚本与断言。

## Conflict check

none

## Rationale

git 未配置 `init.defaultBranch` 时裸仓 HEAD 指向 master，clone 后检出失败，CI 因此报红。

## Files

- skills/way2cr/tests/test_reviewctl.py

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- 在未配置默认分支的 git 环境中复跑全量测试通过
