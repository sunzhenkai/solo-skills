# 补齐 glab mr create 在 fork 仓非交互卡死的防呆规则

- target: skills/repo-manager
- mode: update
- patch: 20261223-180800-glab-fork-non-tty
- risk: low
- status: proposed

## Intent

在 `references/git-ops.md` 的 `glab mr create` 示例中显式传入 `-R group/repo` 与 `--yes`，并在 `references/pitfalls.md` 的 `glab CLI` 小节记录「GitLab 项目存在 `forked_from_project` 时，即使本地只有单个 `origin` 且传了 `--yes`，`glab mr create` 仍会弹出 TTY 选仓菜单并忽略非交互 stdin 导致挂起」这一通用踩坑及解法（传 `-R <group>/<repo>` 或直调 GitLab REST API）。不改变触发条件、确认门禁或现有工作流。

## Conflict check

none（与 `SKILL.md` 及 `references/git-ops.md` 既有 MR 创建确认门禁和 `glab` 回退定位一致）。

## Rationale

在无 TTY 的自动化/Agent 环境中，对带上游 fork 元数据的 GitLab 仓库执行裸 `glab mr create --yes` 会静默卡死直至手动中断；把 `-R` 写入示例并记录根因与 REST API 回退路径，可将同类问题从挂死数分钟降至一次性成功。

## Files

- `skills/repo-manager/references/git-ops.md`：`glab mr create` 示例补齐 `-R group/repo` 与 `--yes`。
- `skills/repo-manager/references/pitfalls.md`：`glab CLI` 小节新增 fork 仓 `glab mr create` 无 TTY 卡死踩坑与解法。

## Validation

- `git apply --check --recount audit/repo-manager/patches/20261223-180800-glab-fork-non-tty/change.patch`
- `git diff --check -- skills/repo-manager`
- `make check-names && make check-style`
- `python3 -m unittest discover -s skills/repo-manager/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
