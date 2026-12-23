# Result

- Status: applied & verified
- Applied: `git apply --recount` on `skills/project-patterns/{SKILL.md,references/agent-api-access.md}`
- Tests: `python3 -m unittest discover -s skills/project-patterns/tests -p 'test_*.py'` → Ran 23 tests, OK; `git diff --check` clean
