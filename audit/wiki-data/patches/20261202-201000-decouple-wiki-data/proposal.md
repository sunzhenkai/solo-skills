# 明确 wiki-data 仅适用于本地 Markdown wiki 工作区

- target: skills/wiki-data
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

在 wiki-data SKILL.md 补充「仅适用于本地 Markdown wiki 工作区」适用范围边界，并添加契约断言。

## Conflict check

配套解耦 patch：`skills/session-wrap/patches/20261202-201000-decouple-wiki-data/`、`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`

## Rationale

防止在已采用其他知识库的工作区被误选。

## Files

- `skills/wiki-data/SKILL.md`
- `skills/wiki-data/tests/test_wiki_data_contract.py`

## Validation

- `git apply --check --recount skills/wiki-data/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/wiki-data`
- `python3 -m unittest discover -s skills/wiki-data/tests -p 'test_*.py'`
