# 自动无风险清理 worktree 同步清空壳目录

- target: skills/way2ship
- mode: update
- patch: 20261206-222200-worktree-cleanup
- risk: low
- status: proposed

## Intent

在 `way2ship` 第 3.4 步自动无风险清理中明确优先调用 `taskflow` 的 `cleanup_worktree.py`（手工 worktree 删完同步清掉空父目录并 `git worktree prune`），避免自动闭环后留下 `registry.json` 与空壳目录。

## Conflict check

none（配套 patch：`skills/taskflow/patches/20261206-222200-worktree-cleanup`、`skills/session-wrap/patches/20261206-222200-worktree-cleanup`）。

## Rationale

`way2ship` 复用 `session-wrap` 清理规则自动删 worktree；在步骤中显式约束统一清理脚本与空目录/prune，消除空壳 worktree 累积。

## Files

- `skills/way2ship/SKILL.md`：第 3.4 步补充 `cleanup_worktree.py` 与空父目录/`git worktree prune` 要求。
- `skills/way2ship/tests/test_way2ship_contract.py`：补充文本契约断言。

## Validation

- 应用前：`git apply --check --recount skills/way2ship/patches/20261206-222200-worktree-cleanup/change.patch`
- 应用后：`python3 -m unittest discover -s skills/way2ship/tests -p 'test_*.py'`
