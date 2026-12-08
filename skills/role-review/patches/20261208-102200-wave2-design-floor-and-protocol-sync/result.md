# Result

- Status: applied & verified
- Applied: `git apply --recount` on `skills/role-review/{SKILL.md,references/{inference-and-speed,protocol,roles/design}.md}`
- Tests: `python3 -m unittest discover -s skills/role-review/tests -p 'test_*.py'` → Ran 16 tests, OK; `git diff --check` clean
