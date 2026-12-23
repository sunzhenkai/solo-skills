# way2fix 改名与引用同步（way2*）

- target: skills/way2fix
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

将 way-to-fix 改名为 way2fix，统一 way2* 命名并更新 evals 与契约测试。

## Files

- `skills/way2fix/SKILL.md`
- `skills/way2fix/evals/cases.yaml`
- `skills/way2fix/tests/test_way2fix_contract.py`

## Validation

- `python3 -m unittest discover -s skills/way2fix/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
