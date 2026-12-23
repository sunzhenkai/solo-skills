# Result

- target: skills/agent-roster
- mode: update
- patch: 20261215-165500-run-status-failed-and-smoke-check
- risk: medium
- status: failed
- applied-at: 2026-12-15T16:56:00+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: fail (`SyntaxError` in `run_status.py:75` caused by unescaped newline in patch generator heredoc)
- privacy check: pass
- mode check: pass

## Notes

已回滚生产文件，将在新 patch `20261215-165700-run-status-failed-and-smoke-check` 中直接写入并经 `py_compile` 预检后重新生成与应用。
