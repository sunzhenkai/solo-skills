# push 前扫密钥前置预检与误报豁免闭环

- target: skills/commit-push
- mode: update
- patch: 20261206-092900-secret-scan-allowlist-loop
- risk: medium
- status: proposed

## Intent

改进 `commit-push` 的「push 前扫密钥」流程：
1. 在推送前本就需要用户确认的场景（默认分支、共享远程或由 `session-wrap` 触发），前置执行与 `grepom push` 同口径的只读 `grepom scan` 预检，命中时直接并入同轮推送确认，消除二次打断。
2. 核验为全部明确误报时，将唯一默认推荐从 `grepom push -f` 绕过改为「写入豁免（优先 `.grepom.yml` 同级 `gitleaks.toml` 按值精确匹配，否则仓内 `.gitleaksignore`）→ 正常 `grepom push` 复验推送」，将 `grepom push -f` 降为一次性备选；存在真密钥或存疑时明确不提供 allowlist 或 `-f` 选项。

非目标：不改变暂存、提交说明、冲突处理或 `grepom` 缺失回退规则。

## Conflict check

none。与 `session-wrap` 的配套 patch `skills/session-wrap/patches/20261206-092900-prescan-secrets-before-push/` 协同：由 `commit-push` 承担扫描与豁免规则唯一真源，`session-wrap` 仅在 `references/branch-merge.md` 前移预检时机并引用本节。

## Rationale

既有正文把误报处理写成「确认后 `grepom push -f`」，把 allowlist 弱化为口头顺带提示，导致仓库既有误报在每次 push 时反复拦截；且缺少确认前只读预检导致默认分支或收尾流程在用户拍板后才撞墙。本改动建立「扫描 → 核验 → 落盘豁免 → 复验通过」自修闭环，并用契约测试守卫。

## Files

- `skills/commit-push/SKILL.md`：更新「push 前扫密钥」节，补前置只读预检与误报豁免自修闭环。
- `skills/commit-push/tests/test_commit_push_contract.py`：同步更新并新增守卫断言。

## Validation

- 应用前：`git apply --check --recount skills/commit-push/patches/20261206-092900-secret-scan-allowlist-loop/change.patch`
- 应用后：`git diff --check -- skills/commit-push`、`python3 -m pytest skills/commit-push/tests tests -q`、`make check-names`、`make check-style`
