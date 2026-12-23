# 磁盘或配额写满判为 inconclusive

- target: skills/way2cr
- mode: update
- patch: 20261223-160102-disk-full-inconclusive
- risk: medium
- status: proposed

## Intent

`test-mr` 遇到 `disk quota exceeded` / `no space left on device` 导致的构建失败时返回 `inconclusive`。同时存在真实编译错误或失败用例时仍为失败。

## Conflict check

none

## Rationale

写满时出错的常是依赖包，go 会把依赖它的包标成 `[build failed]`，原逻辑因此误报为代码失败。验效：配额写满的日志返回 `inconclusive`，且 `failed_packages` 为空。

## Files

- `skills/way2cr/scripts/reviewctl.py`：环境错误识别与失败包归类
- `skills/way2cr/references/mr-mode.md`：状态表
- `skills/way2cr/evals/cases.yaml`：更新 `mr-test-isolated-env`
- `skills/way2cr/tests/`：写满与真实失败并存的组合

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
