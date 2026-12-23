# Result

- target: skills/taskflow
- mode: update
- patch: 20261217-165812-cleanup-merged-into-ref
- risk: medium
- status: failed
- applied-at: 2026-12-17T16:59:10+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check`: pass
- target tests: `python3 -m unittest discover -s skills/taskflow/tests -v` -> 76 passed, 1 error (`test_delete_branch_with_merged_into_deletes_remote_merged_and_preserves_unmerged`: first `run_cleanup` call removed worktree/registry, so second `run_cleanup` on same task hit `already-clean` with `cleaned: []`)
- privacy check: pass
- mode check: pass

## Notes

`cleanup_worktree.py` and `worktree.md` changes applied cleanly; follow-up fix patch created to isolate the no-`--merged-into` test case in `tests/test_cleanup_worktree.py`.
