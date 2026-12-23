# 解除 project-atlas 与 wiki-data 的硬耦合

- target: skills/project-atlas
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

将 project-atlas 与 wiki-data 的边界/分工表述改为中性的「既有知识库/wiki」，并更新契约测试。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

Atlas 只需与项目既有知识库保持边界清晰，不需硬编码特定本地 wiki skill。

## Files

- `skills/project-atlas/SKILL.md`
- `skills/project-atlas/references/maintenance.md`
- `skills/project-atlas/tests/test_project_atlas_contract.py`

## Validation

- `git apply --check --recount skills/project-atlas/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/project-atlas`
- `python3 -m unittest discover -s skills/project-atlas/tests -p 'test_*.py'`
