# role-review 改名与引用同步（way2*）

- target: skills/role-review
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

同步入站引用：way-to-cr -> way2cr。

## Files

- `skills/role-review/SKILL.md`
- `skills/role-review/tests/test_role_review_contract.py`

## Validation

- `python3 -m unittest discover -s skills/role-review/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
