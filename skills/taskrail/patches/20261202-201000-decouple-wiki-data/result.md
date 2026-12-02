# Result

- target: skills/taskrail
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: failed
- applied-at: 2026-12-02T20:13:11+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: fail (`NameError: name 'explore' is not defined` in `test_close_routes_knowledge_to_owning_skills`)
- privacy check: pass
- mode check: pass

## Notes

`self.assertNotIn("wiki-data", explore)` 误放进 `test_close_routes_knowledge_to_owning_skills`，已新建 `20261202-201300-fix-taskrail-test-scope` 修复作用域。
