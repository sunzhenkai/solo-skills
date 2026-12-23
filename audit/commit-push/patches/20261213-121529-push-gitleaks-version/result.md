# Result: 补记 grepom push 的工作区 gitleaks 配置版本边界

- **Status**: applied（本地已验证，未提交 / 未推送）
- **Mode**: update
- **Risk**: low

## 落地
- `skills/commit-push/references/secret-scan.md`：新增 `## grepom 版本边界`（+4 行），记录 `grepom push` 自 v0.1.15 起才自动加载 `.grepom.yml` 同级 `gitleaks.toml`，旧版本用 `grepom update` 升级或追加 `--gitleaks-config`。

## 验证
- `python3 -m pytest skills/commit-push/tests -q` → 31 passed
- `python3 -m pytest tests -q` → 21 passed，2 failed 为改动前既有失败（`test_no_nested_skill_md` 命中仓内 `role-review/references/roles/SKILL.md`；`test_output_style` 在 macOS 上 tmp 路径 `/var` 与 `/private/var` 不一致），已用 `git stash` 复核基线一致
- `make check-style` → OK；`make check-names` → OK
- `git apply --check --recount` → 通过；`git diff --check -- skills/commit-push/references/secret-scan.md` → 通过

## 待办
- 上游提交与推送 `solo-skills`（公开仓）后，dotfiles 侧 `make skills-lock-update` 重锁并 `dotf agents -c` 重装到 `~/.agents/skills/commit-push`，改动才对使用中的 skill 生效。
