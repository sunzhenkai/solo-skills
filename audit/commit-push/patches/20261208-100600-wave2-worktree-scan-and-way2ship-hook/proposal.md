# Proposal: 补齐 commit-push linked worktree 扫描口径与 /way2ship 受控接口

- **Target**: `skills/commit-push/SKILL.md`
- **Risk**: low（补边界口径，保持全部确认门禁与体积限制）

## Problem
1. 配置仓在 linked worktree 中运行 `grepom scan <repo>` 时可能仅扫描主仓路径而漏扫 worktree 改动，需要显式补全 `-p <worktree>` + `--gitleaks-config` 用法。
2. `way2ship` 声明跳过 `commit-push` 默认分支推送前二次确认，而 `commit-push` 侧未显式声明该受控豁免接口。

## Changes
1. 在「push 前扫密钥」补充 linked worktree 下 `grepom scan -p <worktree> --gitleaks-config <gitleaks.toml>` 的明确口径。
2. 在「何时问用户」末尾显式声明仅 `/way2ship` 显式调用且未命中高风险硬闸时可沿用一次性授权跳过默认分支二次确认，其余门禁一律保留。

## Verification
- `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`
- `make check-names && make check-style`
