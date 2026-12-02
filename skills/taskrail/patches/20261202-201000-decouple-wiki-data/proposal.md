# 解除 taskrail 与 wiki-data 的硬耦合

- target: skills/taskrail
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

将 taskrail close 与 explore 中的知识库读写改为中性「既有知识库（无则留在 SUMMARY）」，去除 `wiki-data` 与默认 `docs/wiki/` 写死，并更新契约测试。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

taskrail 作为通用任务轨道不应预设具体知识库路径或工具。

## Files

- `skills/taskrail/references/close.md`
- `skills/taskrail/references/explore.md`
- `skills/taskrail/tests/test_neighbor_skill_contract.py`

## Validation

- `git apply --check --recount skills/taskrail/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/taskrail`
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
