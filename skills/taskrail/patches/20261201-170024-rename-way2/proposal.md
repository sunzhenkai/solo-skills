# taskrail 改名与引用同步（way2*）

- target: skills/taskrail
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

同步入站引用：way-to-cr -> way2cr。

## Files

- `skills/taskrail/evals/cases.yaml`
- `skills/taskrail/references/close.md`
- `skills/taskrail/references/review.md`
- `skills/taskrail/references/router.md`
- `skills/taskrail/tests/test_taskrail_contract.py`

## Validation

- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
