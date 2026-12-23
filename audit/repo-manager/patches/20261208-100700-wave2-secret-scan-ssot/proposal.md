# Proposal: 明确 repo-manager 单仓密钥扫描核验以 commit-push 为 SSOT

- **Target**: `skills/repo-manager/references/git-ops.md`
- **Risk**: low（文档去重与 SSOT 指引）

## Problem
`repo-manager/references/git-ops.md` 与 `commit-push` 同时描述 `grepom push` 密钥扫描与 `-f` 处理，存在跨 skill 规则漂移风险。

## Changes
- 在 `references/git-ops.md`「安全 push 与 secret scan」节明示单仓提交后的安全推送、命中核验与豁免规则以 `commit-push` 为单一事实源，本节仅保留 `grepom` 命令速查。

## Verification
- `python3 -m unittest discover -s skills/repo-manager/tests -p 'test_*.py'`
- `make check-names && make check-style`
