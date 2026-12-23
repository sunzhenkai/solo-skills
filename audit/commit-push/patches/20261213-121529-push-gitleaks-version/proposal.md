# Proposal: 补记 grepom push 的工作区 gitleaks 配置版本边界

- **Target**: `skills/commit-push/references/secret-scan.md`
- **Risk**: low（references 细则补充，不改流程与门禁）

## Problem
`grepom push` 直到 v0.1.15 才与 `scan` 一样自动加载 `.grepom.yml` 同级的 `gitleaks.toml`；v0.1.14 及更早只认 `--gitleaks-config`。在旧版本上，已写入工作区 `gitleaks.toml` 的按值豁免会被 `push` 误报为命中，读者按现有「核验 → 写豁免 → 复验」流程处理仍会再次被拦。

## Changes
在 `## 前置只读预检` 与 `## 命中核验与处置` 之间新增 `## grepom 版本边界`：记录版本边界与 `grepom update` 升级路径；暂不能升级时改为追加 `--gitleaks-config <工作区>/gitleaks.toml` 复验，仍不改用 `-f`。

## Verification
- `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-style`
