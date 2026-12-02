# 解除 way2fix 与 wiki-data 的硬耦合

- target: skills/way2fix
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

将 way2fix 的预检与沉淀改为中性的「既有知识库/经验库（无则留在交付说明）」，移除对 `wiki-data` 的点名，并更新契约测试。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

问题修复闭环应在任意知识库体系下复用，不绑定特定本地 wiki skill。

## Files

- `skills/way2fix/SKILL.md`
- `skills/way2fix/tests/test_way2fix_contract.py`

## Validation

- `git apply --check --recount skills/way2fix/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/way2fix`
- `python3 -m unittest discover -s skills/way2fix/tests -p 'test_*.py'`
