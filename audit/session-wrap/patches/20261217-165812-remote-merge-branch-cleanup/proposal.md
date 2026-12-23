# 补齐经临时集成 worktree 推远端后的本地分支安全清理指引

- target: skills/session-wrap
- mode: update
- patch: 20261217-165812-remote-merge-branch-cleanup
- risk: low
- status: proposed

## Intent

补齐 `references/branch-merge.md` 第 3 节「确认后落地」第 3 条的协作盲点：当默认分支主工作区脏、改动经临时集成 worktree 合入并推送到 `origin/<target>` 而本地 `HEAD` 仍停在旧基线时，`git branch -d` 会误报分支未合入；明确要求先以 `git merge-base --is-ancestor <branch> origin/<target>` 核验（或向 `cleanup_worktree.py` 传入 `--delete-branch --merged-into origin/<target>`）通过后再删除本地分支，严禁未经祖先核验直接强删。

非目标：不修改 `SKILL.md`、不放宽授权隔离或推送门禁。

## Conflict check

none。保留原有 `git branch -d` 与 `cleanup_worktree.py` 契约断言；配套 patch 为 `skills/taskflow/patches/20261217-165812-cleanup-merged-into-ref`（及 `20261217-170038-fix-merged-into-test`）。

## Rationale

与 `taskflow` 新增的 `cleanup_worktree.py --merged-into <ref>` 对齐，使 `session-wrap` 在脏主工作区临时 worktree 推远端路径下有明确、可守卫的安全删分支口径。

## Files

- `skills/session-wrap/references/branch-merge.md`：第 59 行补入临时集成 worktree 推远端后删本地分支的 `git merge-base --is-ancestor` 与 `cleanup_worktree.py --delete-branch --merged-into origin/<target>` 校验要求
- `skills/session-wrap/tests/test_session_wrap_contract.py`：在 `test_worktree_cleanup_prevents_empty_shell_leftovers` 追加 `merge-base --is-ancestor` 与 `--merged-into` 守卫断言

## Validation

- 应用前：`git apply --check --recount skills/session-wrap/patches/20261217-165812-remote-merge-branch-cleanup/change.patch`
- 应用后：`git diff --check -- skills/session-wrap`、`python3 -m unittest discover -s skills/session-wrap/tests -v`、`make check-names && make check-style`
