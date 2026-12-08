# Vault Audited 协议（受管快照型 Skill）

适用于无 `.git` 根、但由外部版本化 vault / 快照管理工具托管的 Skill（安装目录含受管快照标记，如 `.vault-owned` 或环境约定的元数据文件）。

## Step 0：前置判型（1 条命令）

在读取完整 Git patch 文档前，先执行一次托管类型判定：

```bash
git -C "<skill-dir>" rev-parse --show-toplevel 2>/dev/null || test -f "<skill-dir>/<vault-marker>"
```

- 命中 Git 根 → 走 [patch-protocol.md](patch-protocol.md)。
- 无 Git 根但命中受管快照标记（如 `.vault-owned`）→ 走本协议（Vault Audited）。
- 二者皆无 → 停止并报告无法安全应用。

## Vault Audited 六步流程

1. **只读核对基线**：读取 `<skill-dir>/<vault-marker>` 记录基线 `version` 与校验哈希（若需拉取最新远端基线，先经用户确认再执行对应同步命令）。
2. **基线备份**：把整棵 `<skill-dir>` 备份到临时目录（如 `<tmp>/before/`），作为本地兜底与 diff 对照基线。
3. **生成审计 Diff（不囤积进包）**：在 `<tmp>/after/` 形成拟改动副本，执行 `git diff --no-index <tmp>/before <tmp>/after` 生成可读 diff 与本轮 proposal；**不要把 `patches/` 历史长期囤积进受管包内**，避免触及包体积上限（如 1 MiB 压缩限制）。
4. **风险门禁**：按 [workflow.md](workflow.md) 第 3 步判定 `low` / `medium` / `high`，`medium` / `high` 展示摘要与 diff 等用户明确确认。
5. **本地应用与远端快照隔离**：确认后仅写入本地 `<skill-dir>` 并完成校验；向远端 vault 推送新快照或执行全局 sync / apply 属于共享/远端变更，须另行取得用户明确确认后再执行（`<vault-cli> push/add` 与 `<vault-cli> sync/apply`）。
6. **回滚点与验证**：在汇报中附基线版本回滚命令（`<vault-cli> rollback/use <id>@<base_version>`），并跑目标 Skill 自带检查（若无则核对 frontmatter 与引用路径）及清理 `<tmp>` 副本。
