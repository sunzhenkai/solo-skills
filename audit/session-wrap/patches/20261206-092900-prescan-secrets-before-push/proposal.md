# 收尾第一轮只读核对前移密钥扫描预检

- target: skills/session-wrap
- mode: update
- patch: 20261206-092900-prescan-secrets-before-push
- risk: medium
- status: proposed

## Intent

在 `session-wrap` 的 `references/branch-merge.md`「1. 只读核对」中新增 1 条条件检查：凡本轮拟推送且 `grepom` 可用时，按 `commit-push` 的「前置只读预检」跑与 `grepom push` 同口径的只读 `grepom scan`；干净则省略，命中则在第一轮完成只读核验并直接并入第一轮推送拍板，避免用户确认推送后在第二轮执行时再被扫描拦截。

非目标：不修改 `SKILL.md` 主文件（非代码或无需推送会话零额外负担）；不复制 `commit-push` 的核验与豁免细则。

## Conflict check

none。与 `commit-push` 的配套 patch `skills/commit-push/patches/20261206-092900-secret-scan-allowlist-loop/` 协同：规则真源留在 `commit-push`，本 patch 仅前移调用时机。

## Rationale

`session-wrap` 第一轮只读核对原本只查分支、工作区与 MR/CI，把密钥扫描推迟到第二轮执行 `commit-push` 时才触发，导致含既有误报的仓库总是在用户确认后多打断一轮。把只读预检下沉在 `branch-merge.md` 可在不膨胀主文件的前提下实现一轮拍板闭环。

## Files

- `skills/session-wrap/references/branch-merge.md`：在「1. 只读核对」新增密钥扫描预检条目。
- `skills/session-wrap/tests/test_session_wrap_contract.py`：新增守卫断言。

## Validation

- 应用前：`git apply --check --recount skills/session-wrap/patches/20261206-092900-prescan-secrets-before-push/change.patch`
- 应用后：`git diff --check -- skills/session-wrap`、`python3 -m pytest skills/session-wrap/tests tests -q`、`make check-names`、`make check-style`
