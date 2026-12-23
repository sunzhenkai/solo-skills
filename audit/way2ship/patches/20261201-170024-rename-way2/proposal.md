# way2ship 改名与引用同步（way2*）

- target: skills/way2ship
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

将 deliver 改名为 way2ship，统一 way2* 命名并同步内部 way2fix 引用、evals 与契约测试。

## Files

- `skills/way2ship/SKILL.md`
- `skills/way2ship/evals/cases.yaml`
- `skills/way2ship/patches/20261201-152930-rename-to-deliver/change.patch`
- `skills/way2ship/patches/20261201-152930-rename-to-deliver/proposal.md`
- `skills/way2ship/patches/20261201-152930-rename-to-deliver/result.md`
- `skills/way2ship/tests/test_way2ship_contract.py`

## Validation

- `python3 -m unittest discover -s skills/way2ship/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
