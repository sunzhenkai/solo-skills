# Result

- target: skills/project-explore
- mode: update
- patch: 20261202-201000-decouple-wiki-data
- risk: medium
- status: applied
- applied-at: 2026-12-02T20:12:33+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/project-explore/tests -p 'test_*.py'` (OK)
- privacy check: pass
- mode check: pass

## Notes

none
