# Result

- Status: applied & verified
- Applied: `git apply --recount` on `skills/agent-roster/{SKILL.md,references/{roles,selection,maintenance,trace-format,flow-stages}.md,tests/gate_lines.txt}`
- Tests: `python3 -m unittest discover -s skills/agent-roster/tests -p 'test_*.py'` → Ran 42 tests, OK; `git diff --check` clean
