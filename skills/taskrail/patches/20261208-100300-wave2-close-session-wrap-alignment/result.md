# Result

- Status: applied & verified
- Applied: `git apply --recount` on `skills/taskrail/references/close.md`
- Tests: `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'` → Ran 189 tests, OK (skipped=3); `git diff --check` clean
