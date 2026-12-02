# Vault Audited 协议（受管快照型 Skill）

适用于无 `.git` 根、但由外部版本化 vault 托管的 Skill（安装目录含 `.senv-owned` 等受管快照标记）。

## Step 0：前置判型（1 条命令）

在读取完整 Git patch 文档前，先执行一次托管类型判定：

```bash
git -C "<skill-dir>" rev-parse --show-toplevel 2>/dev/null || test -f "<skill-dir>/.senv-owned"
```

- 命中 Git 根 → 走 [patch-protocol.md](patch-protocol.md)。
- 无 Git 根但命中 `.senv-owned`（或同类受管快照标记）→ 走本协议（Vault Audited）。
- 二者皆无 → 停止并报告无法安全应用。

## Vault Audited 六步流程

1. **同步与基线**：先执行 vault 同步（如 `senv sync`），读取 `<skill-dir>/.senv-owned` 记录基线 `version` 与 `sha256`。
2. **基线备份**：把整棵 `<skill-dir>` 备份到临时目录（如 `<tmp>/before/`），作为本地兜底与 diff 对照基线。
3. **生成审计 Diff（不囤积进包）**：在 `<tmp>/after/` 形成拟改动副本，执行 `git diff --no-index <tmp>/before <tmp>/after` 生成可读 diff 与本轮 proposal；**不要把 `patches/` 历史长期囤积进受管包内**，避免触及包体积上限（如 1 MiB 压缩限制）。
4. **风险门禁**：按 [workflow.md](workflow.md) 第 3 步判定 `low` / `medium` / `high`，`medium` / `high` 展示摘要与 diff 等用户明确确认。
5. **应用与快照入库**：确认后写入 `<skill-dir>`，推送新版本快照并附变更备注（如 `senv skill add <id> --source <skill-dir> --force --note "<摘要>"`），再执行 `senv sync && senv skill apply <id> --yes` 验证展开一致。
6. **回滚点与验证**：在汇报中附基线版本回滚命令（如 `senv skill version use <id>@<base_version> && senv skill apply <id> --yes`），并跑目标 Skill 自带检查（若无则核对 frontmatter 与引用路径）及清理 `<tmp>` 副本。
