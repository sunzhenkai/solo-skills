# 对齐 test_skill_contract.py 中的 test-mr 契约断言

- target: skills/way2cr
- mode: update
- patch: 20261202-120800-fix-contract-test-mr-cmd
- risk: low
- status: proposed

## Intent

将 `tests/test_skill_contract.py` 中的 `self.assertIn("reviewctl test-mr", MR)` 修正为 `self.assertIn("test-mr", MR)` 与 `self.assertIn("reviewctl.py", MR)`，以匹配 `references/mr-mode.md` 的实际命令写法。

## Conflict check

none

## Rationale

`references/mr-mode.md` 使用完整命令 `reviewctl.py --root <workspace-root> test-mr`，修正契约测试断言即可准确守卫该入口存在。

## Files

- `skills/way2cr/tests/test_skill_contract.py`：修正 `test_remote_write_and_credentials` 中的 `test-mr` 断言

## Validation

- `git apply --check --recount skills/way2cr/patches/20261202-120800-fix-contract-test-mr-cmd/change.patch`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py' -v`
