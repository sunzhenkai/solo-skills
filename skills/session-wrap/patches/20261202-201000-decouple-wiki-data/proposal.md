# 解除 session-wrap 与 wiki-data 的硬耦合

- target: skills/session-wrap
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: proposed

## Intent

移除 session-wrap 对 wiki-data 的硬编码点名与 `kind: pitfall` 绑定，改为中性的「既有知识库」（无则留在交接），并更新契约测试与守卫。

## Conflict check

配套解耦 patch：`skills/way2better/patches/20261202-201000-decouple-wiki-data/`、`skills/project-atlas/patches/20261202-201000-decouple-wiki-data/`、`skills/project-explore/patches/20261202-201000-decouple-wiki-data/`、`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`、`skills/trouble-grill/patches/20261202-201000-decouple-wiki-data/`、`skills/way2fix/patches/20261202-201000-decouple-wiki-data/`、`skills/wiki-data/patches/20261202-201000-decouple-wiki-data/`

## Rationale

知识库路由由项目/工作区各自声明，通用收尾 skill 不应硬编码特定 wiki 实现，同时契约测试可验证解耦与无残留。

## Files

- `skills/session-wrap/SKILL.md`
- `skills/session-wrap/references/detour-review.md`
- `skills/session-wrap/references/plan-synthesis.md`
- `skills/session-wrap/references/incomplete-abort.md`
- `skills/session-wrap/tests/test_session_wrap_contract.py`

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261202-201000-decouple-wiki-data/change.patch`
- `git diff --check -- skills/session-wrap`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
