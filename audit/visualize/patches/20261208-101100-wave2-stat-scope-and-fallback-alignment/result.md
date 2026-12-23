# Result

- Status: applied & verified
- Applied: `git apply --recount` on `skills/visualize/{SKILL.md,references/{brief,verify,routing}.md}`
- Tests: `python3 -m unittest discover -s skills/visualize/tests -p 'test_*.py'` → Ran 13 tests, OK; `git diff --check` clean
