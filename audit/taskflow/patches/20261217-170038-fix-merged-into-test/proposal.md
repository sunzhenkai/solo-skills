# 隔离 cleanup_worktree --merged-into 单测任务夹具

- target: skills/taskflow
- mode: update
- patch: 20261217-170038-fix-merged-into-test
- risk: low
- status: proposed

## Intent

修复 `tests/test_cleanup_worktree.py` 中 `test_delete_branch_with_merged_into_deletes_remote_merged_and_preserves_unmerged`：为不带 `--merged-into` 的对照验证单独使用独立任务，避免首次 `run_cleanup` 移除 worktree 与 `registry.json` 后第二次对同一任务名清理命中 `already-clean`；同时补测 `--merged-into` 单独使用不带 `--delete-branch` 时报错退出。

## Conflict check

none。紧接 `skills/taskflow/patches/20261217-165812-cleanup-merged-into-ref` 之后仅更新测试文件。

## Rationale

`cleanup_worktree.py` 在首次清理时会原子删除 worktree 与 `registry.json`，即便因未传 `--merged-into` 拒绝删分支，worktree 目录已不存在；分开两个独立任务名才能同时覆盖「无 `--merged-into` 拒删」与「传 `--merged-into` 全链清理」两类断言。

## Files

- `skills/taskflow/tests/test_cleanup_worktree.py`：拆分对照任务名并校验 `--merged-into` 需要搭配 `--delete-branch`

## Validation

- 应用前：`git apply --check --recount skills/taskflow/patches/20261217-170038-fix-merged-into-test/change.patch`
- 应用后：`git diff --check -- skills/taskflow`、`python3 -m unittest discover -s skills/taskflow/tests -v`
