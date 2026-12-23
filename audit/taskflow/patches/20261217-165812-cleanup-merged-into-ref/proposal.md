# 支持按远端目标 ref 校验合入后再安全删除任务分支

- target: skills/taskflow
- mode: update
- patch: 20261217-165812-cleanup-merged-into-ref
- risk: medium
- status: proposed

## Intent

解决 `cleanup_worktree.py --delete-branch` 在「主工作区有未提交改动、任务分支通过临时集成 worktree `--no-ff` 合入并推至 `origin/<target>`、而主工作区本地默认分支 `HEAD` 仍停在旧基线」时被 `git branch -d` 误判未合入并报错退出的盲点。

本轮更新为 `cleanup_worktree.py` 的 `--delete-branch` 增加可选 `--merged-into <ref>` 参数，并同步更新 `references/worktree.md` 与 `tests/test_cleanup_worktree.py`：当 `git branch -d <branch>` 因本地 `HEAD` 未推进失败且传入 `--merged-into <ref>` 时，先校验 `<ref>` 为有效提交且 `git merge-base --is-ancestor refs/heads/<branch> <ref>` 成立，全部通过后才删除该本地分支，并在 JSON 回执中记录 `merged_into`；否则仍拒绝删除并写入 `branch_errors`。

非目标：不放宽无 `--merged-into` 时的 `git branch -d` 安全门禁，不自动执行 `git fetch` 或触碰源仓未提交改动，也不改 `SKILL.md` 正文。

## Conflict check

none。保留原有 `--delete-branch` 默认行为；与配套 patch `skills/session-wrap/patches/20261217-165812-remote-merge-branch-cleanup` 协同落地。

## Rationale

- 在脏主工作区场景下绕过主工作区、经临时 worktree 推送 `origin/<target>` 后，本地 `HEAD` 与远端 `<target>` 暂时分叉，单靠 `git branch -d` 会阻塞自动化收尾，迫使退回手工 `branch -D` 容易跳过祖先校验。
- 引入显式 `--merged-into <ref>` 将远端祖先校验机械化到清理脚本中，既保住未合入分支绝不被强删的安全边界，又实现清理闭环。

## Files

- `skills/taskflow/scripts/cleanup_worktree.py`：新增 `--merged-into` CLI 参数与 `merged_into` 形参；`git branch -d` 失败且提供 `--merged-into <ref>` 时做提交有效性及 `merge-base --is-ancestor` 双重校验，通过后再删本地分支并记录 `merged_into`
- `skills/taskflow/references/worktree.md`：更新「清理入口」命令签名及 `--merged-into <ref>` 说明
- `skills/taskflow/tests/test_cleanup_worktree.py`：为 `run_cleanup` 补 `merged_into` 支持并新增 `test_delete_branch_with_merged_into_deletes_remote_merged_and_preserves_unmerged` 覆盖脏主工作区 + 远端合入 + 未合入拒删边界

## Validation

- 应用前：`git apply --check --recount skills/taskflow/patches/20261217-165812-cleanup-merged-into-ref/change.patch`
- 应用后：`git diff --check -- skills/taskflow`、`python3 -m unittest discover -s skills/taskflow/tests -v`、`make check-names && make check-style`
