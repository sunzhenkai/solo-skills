# 收尾清理 worktree 同步清 registry 与空父目录

- target: skills/session-wrap
- mode: update
- patch: 20261206-222200-worktree-cleanup
- risk: low
- status: proposed

## Intent

在 `session-wrap` 合入后清理步骤中明确优先调用 `taskflow` 的 `cleanup_worktree.py`（手工建出的 worktree 删完后同步清掉空父目录并执行 `git worktree prune`），防止遗留 `registry.json` 与空壳目录。

## Conflict check

none（配套 patch：`skills/taskflow/patches/20261206-222200-worktree-cleanup`、`skills/way2ship/patches/20261206-222200-worktree-cleanup`）。

## Rationale

原先只要求删除临时分支与关联 worktree，实际执行时仅跑 `git worktree remove` 会留下 `worktrees/<task-id>/registry.json` 与空目录。

## Files

- `skills/session-wrap/references/branch-merge.md`：在「清理已合入临时分支」补齐 `cleanup_worktree.py` 与空壳目录/prune 要求。
- `skills/session-wrap/tests/test_session_wrap_contract.py`：补充文本契约断言。

## Validation

- 应用前：`git apply --check --recount skills/session-wrap/patches/20261206-222200-worktree-cleanup/change.patch`
- 应用后：`python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
