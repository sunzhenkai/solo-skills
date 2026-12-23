# 解除 way2better 与 wiki-data 的硬耦合

- target: skills/way2better
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

移除 way2better 对 wiki-data 的点名绑定，L5 坑库与落地路由改为中性的「既有知识库」，并更新契约测试。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

L5 按需知识与坑库的载体随工作区而异，保持中性表述可避免覆盖工作区既有路由。

## Files

- `skills/way2better/SKILL.md`
- `skills/way2better/references/friction-diagnosis.md`
- `skills/way2better/references/leverage-and-routing.md`
- `skills/way2better/tests/test_way2better_contract.py`

## Validation

- `git apply --check --recount skills/way2better/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/way2better`
- `python3 -m unittest discover -s skills/way2better/tests -p 'test_*.py'`
