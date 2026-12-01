# 收紧 way2better 对 way2ship 的手动触发边界

- target: skills/way2better
- mode: update
- patch: 20261201-215757-way2ship-manual-boundary
- risk: low
- status: proposed

## Intent

将 `way2better` 对 `way2ship` 的引用收紧为「仅在用户显式点名时走 `/way2ship`」，避免 `way2better` 在落地阶段自动路由触发严格手动的 `way2ship`。

## Conflict check

配套 `skills/way2ship/patches/20261201-215756-manual-only-auto-close/`，无其他冲突。

## Rationale

`way2ship` 已锁定为严格手动触发的端到端自动闭环入口，外部 skill 不应代用户主动路由到该入口；在 `way2better` 的边界表、第 5 步与下游路由表同步显式点名约束并补齐契约测试守卫。

## Files

- `skills/way2better/SKILL.md`
- `skills/way2better/references/leverage-and-routing.md`
- `skills/way2better/tests/test_way2better_contract.py`

## Validation

- `git apply --check --recount skills/way2better/patches/20261201-215757-way2ship-manual-boundary/change.patch`
- `python3 -m unittest discover -s skills/way2better/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
