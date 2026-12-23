# 解除 trouble-grill 与 wiki-data 的硬耦合

- target: skills/trouble-grill
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

将 trouble-grill 的执行前预检与排查沉淀改为中性的「既有知识库或经验库」，移除对 `wiki-data` 的点名，并更新契约测试。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

排查预检与归档应适配当前工作区既有知识库，不绑定特定本地 wiki 工具。

## Files

- `skills/trouble-grill/SKILL.md`
- `skills/trouble-grill/tests/test_trouble_grill_contract.py`

## Validation

- `git apply --check --recount skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/trouble-grill`
- `python3 -m unittest discover -s skills/trouble-grill/tests -p 'test_*.py'`
