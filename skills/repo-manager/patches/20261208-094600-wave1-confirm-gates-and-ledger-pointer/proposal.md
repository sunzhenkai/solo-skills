# Wave 1：补齐远端/破坏性操作确认门禁、抬升台账首读并修正 description

- target: skills/repo-manager
- mode: update
- patch: 20261208-094600-wave1-confirm-gates-and-ledger-pointer
- risk: high
- status: proposed

## Intent

1. 在 `SKILL.md` 约定节补齐 MR/PR 创建、打 tag / `tag -p`、`dedup --apply`、`prune --apply --force` 与 GitLab 转移/删除 API 的前置预览与确认门禁（同步提示在 `references/git-ops.md` 与 `references/pitfalls.md`）。
2. 将「任何 repo-manager 操作开始前先检查 `./.repo-manager.md`」内联进 `SKILL.md` 台账节，消除弱指针方差 bug。
3. 修正 `description` 去掉与单仓 `commit-push` 冲突且不符实测的「跨多仓 push」，改为「跨仓密钥扫描（scan）」。

## Conflict check

保留全部 `gate_lines.txt` 锁定行不破坏 `test_repo_manager_gate_lock.py`。

## Rationale

远端创建 MR/PR、推送 Release Tag 与 GitLab 写/删 API 属于不可逆外部操作，原正文缺少确认门；台账必读门禁原藏在弱指针后易漏读。

## Files

- `skills/repo-manager/SKILL.md`
- `skills/repo-manager/references/git-ops.md`
- `skills/repo-manager/references/pitfalls.md`

## Validation

- `git apply --check --recount skills/repo-manager/patches/20261208-094600-wave1-confirm-gates-and-ledger-pointer/change.patch`
- `python3 -m unittest discover -s skills/repo-manager/tests -p 'test_*.py'`
