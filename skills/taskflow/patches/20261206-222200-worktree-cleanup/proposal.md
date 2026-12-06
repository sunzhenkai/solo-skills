# 新增 worktree 统一清理脚本 cleanup_worktree.py

- target: skills/taskflow
- mode: update
- patch: 20261206-222200-worktree-cleanup
- risk: low
- status: proposed

## Intent

为 `taskflow` 补齐与 `prepare_worktree.py` 对称的清理入口 `cleanup_worktree.py`，解决仅执行 `git worktree remove <repo-id>` 导致残留 `registry.json`、空壳 `<task-id>/` 父目录以及源仓 `git worktree prune` 残留的问题。非目标：不改变 `prepare_worktree.py` 建树协议，也不在 `taskflow` 中自动触发清理。

## Conflict check

none（配套 patch：`skills/session-wrap/patches/20261206-222200-worktree-cleanup`、`skills/way2ship/patches/20261206-222200-worktree-cleanup`）。

## Rationale

`prepare_worktree.py` 创建两层目录 `worktrees/<task-id>/<repo-id>/` 并写入 `worktrees/<task-id>/registry.json`，但缺少对称清理脚本，收尾时裸跑 `git worktree remove` 每次都会留下 `registry.json` 与空父目录。

## Files

- `skills/taskflow/SKILL.md`：补充 `cleanup_worktree.py` 清理入口指针。
- `skills/taskflow/references/worktree.md`：新增「清理入口」节说明安全边界与收尾动作。
- `skills/taskflow/scripts/cleanup_worktree.py`：新增 stdlib-only 清理脚本。
- `skills/taskflow/tests/test_cleanup_worktree.py`：新增单仓/多仓、脏 worktree、分支安全删除、手工 worktree、orphan prune 与未知文件保留测试。

## Validation

- 应用前：`git apply --check --recount skills/taskflow/patches/20261206-222200-worktree-cleanup/change.patch`
- 应用后：`python3 -m unittest discover -s skills/taskflow/tests -p 'test_*.py'`、`make check-names`、`make check-style`
