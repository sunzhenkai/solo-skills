# 解除 project-explore 与 wiki-data 的硬耦合

- target: skills/project-explore
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

移除 project-explore 对 wiki-data 的硬编码交接，保留 `WIKI_ROOT` 可选占位符说明并改为「既有知识库」，同步更新契约测试。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

项目探索与持久化交接不应绑定单一本地 wiki 工具，以免误导使用其他知识库的工作区。

## Files

- `skills/project-explore/SKILL.md`
- `skills/project-explore/references/phases.md`
- `skills/project-explore/tests/test_project_explore_contract.py`

## Validation

- `git apply --check --recount skills/project-explore/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/project-explore`
- `python3 -m unittest discover -s skills/project-explore/tests -p 'test_*.py'`
