# way2better 同步 way2* 命名引用

- target: skills/way2better
- mode: update
- patch: 20261201-171136-rename-way2
- risk: low
- status: applied

## Intent

同步入站引用：`way-to-fix` -> `way2fix`、`deliver` -> `way2ship`。

## Files

- `skills/way2better/SKILL.md`
- `skills/way2better/evals/cases.yaml`
- `skills/way2better/references/friction-diagnosis.md`
- `skills/way2better/references/leverage-and-routing.md`
- `skills/way2better/tests/test_way2better_contract.py`

## Validation

- `python3 -m unittest discover -s skills/way2better/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
