# Result

- target: skills/way2cr
- mode: update
- patch: 20261202-120511-mr-render-test-resolve
- risk: medium
- status: failed
- applied-at: 2026-12-02T12:07:22+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py' -v` 31/32 passed, 1 failed (`test_remote_write_and_credentials`: `test_skill_contract.py` asserted `'reviewctl test-mr'` while `references/mr-mode.md` used `reviewctl.py --root <workspace-root> test-mr`)
- privacy check: pass (`make check-names` OK)
- mode check: pass (`make check-style` OK)

## Notes

`references/mr-mode.md` uses `reviewctl.py --root <workspace-root> test-mr`, causing the literal `'reviewctl test-mr'` assertion in `tests/test_skill_contract.py` to fail. Follow-up patch created to align the contract test assertion.
