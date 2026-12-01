# repo-manager 改名与引用同步（way2*）

- target: skills/repo-manager
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

同步入站引用：way-to-cr -> way2cr。

## Files

- `skills/repo-manager/SKILL.md`

## Validation

- `python3 -m unittest discover -s skills/repo-manager/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
