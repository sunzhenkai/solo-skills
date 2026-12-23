# 密钥扫描预检、命中核验与豁免细则

进入推送确认前预检或 `grepom push` 命中拦截时读本页。

## 前置只读预检

推送前需确认时先跑同口径 `grepom scan`：

- 配置仓主工作区：`grepom scan <repo>`（自动加载同级 `gitleaks.toml`）；
- linked worktree：`grepom scan -p <worktree> --gitleaks-config <gitleaks.toml>`；
- 非配置仓：`grepom scan -p <dir>`。

干净则省略；命中则按下方核验流程并入本轮确认，避免确认后再次被拦。

## grepom 版本边界

`grepom push` 自 v0.1.15 起（用 `grepom version` 查询，勿用 `--version`）才与 `scan` 一样自动加载 `.grepom.yml` 同级的 `gitleaks.toml`。更早版本（如 v0.1.14）只认 `--gitleaks-config`，会把已核验的按值豁免误报成命中：先 `grepom update` 升级；暂不能升级时，push 追加 `--gitleaks-config <工作区>/gitleaks.toml` 复验，仍不要改用 `-f`。

## 命中核验与处置

命中时先逐条读取对应文件与行号上下文完成核验，区分「真密钥/存疑」与「明确误报」并标明是否本次新增，再脱敏、不贴明文汇报：

- **存在真密钥或存疑**：保持拦截，给出清理或轮换建议，不提供 allowlist 或 `-f` 选项。
- **全部核验为明确误报**（示例、占位符、单测假值、模型名）：附规则、文件、行号与依据请用户确认，给**唯一默认推荐**：
  1. **（推荐）写入豁免并正常 `grepom push`**：有 `.grepom.yml` 同级 `gitleaks.toml` 时按值精确正则追加，否则写入仓内 `.gitleaksignore`（一并暂存提交）；写入后执行不带 `-f` 的 `grepom push` 复验通过再推送；
  2. **备选**：仅本次执行 `grepom push -f`（仅忽略扫描，非 git 强推），仅在用户针对上述核验结果明确选择后执行。
