# 修复 taskrail 契约测试中的 explore 断言作用域

- target: skills/taskrail
- mode: update
- patch: 20261202-201300-fix-taskrail-test-scope
- risk: medium
- status: proposed

## Intent

将 `self.assertNotIn("wiki-data", explore)` 从 `test_close_routes_knowledge_to_owning_skills` 移至 `test_explore_reads_existing_knowledge_first`。

## Conflict check

配套解耦 patch：`skills/taskrail/patches/20261202-201000-decouple-wiki-data/`

## Rationale

修复测试变量作用域错误，使 `explore.md` 与 `close.md` 均受无 `wiki-data` 守卫。

## Files

- `skills/taskrail/tests/test_neighbor_skill_contract.py`

## Validation

- `git apply --check --recount skills/taskrail/patches/20261202-201300-fix-taskrail-test-scope/change.patch`
- `git diff --check -- skills/taskrail`
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
