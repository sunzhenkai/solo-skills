# commit-push 改名与引用同步（way2*）

- target: skills/commit-push
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

同步入站引用：way-to-cr -> way2cr。

## Files

- `skills/commit-push/SKILL.md`
- `skills/commit-push/tests/test_commit_push_contract.py`

## Validation

- `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
