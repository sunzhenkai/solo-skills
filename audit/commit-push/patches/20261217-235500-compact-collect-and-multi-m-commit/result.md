# Result

- target: skills/commit-push
- mode: update
- patch: 20261217-235500-compact-collect-and-multi-m-commit
- risk: medium
- status: failed
- applied-at: 2026-12-18T00:01:00+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'` FAIL (32/33 ok, 1 fail: `test_commit_uses_multi_m_without_command_substitution_and_lazy_secret_ref` 的 `assertNotIn("$(cat <<'EOF'", sec)` 误命中正文说明句 `免 $(cat <<'EOF') 破坏前缀审批`)；仓级 `tests/` 23/23 ok、`make check-names` pass、`make check-style` pass (0 warnings)
- privacy check: pass
- mode check: pass

## Notes

`change.patch` 本身应用干净，且全部既有 31 项单测与仓级门禁均通过；仅新增守卫断言范围过宽（检查了整节正文而非 `bash` 代码块）。按 patch 协议不改写已应用目录，在后续新 patch `20261218-000330-fix-multi-m-contract-assertion` 中收紧断言目标至代码块与 `git commit -m "$("` 模式。
