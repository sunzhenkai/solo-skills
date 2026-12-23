# Proposal: 精简 repo-manager 常驻 description

- **Target**: `skills/repo-manager/SKILL.md`
- **Risk**: low（缩短常驻触发描述，不改变任何行为与门禁）

## Problem
`repo-manager` 的 `description` 达 166 字，可进一步精简。

## Changes
- 将 `description` 压至 ~114 字，保留 `grepom`/`glab`、批量同步克隆/状态/密钥扫描、MR/PR/pipeline/tag 与目录跳转触发词。

## Verification
- `python3 -m unittest discover -s skills/repo-manager/tests -p 'test_*.py'`
- `make check-style`
