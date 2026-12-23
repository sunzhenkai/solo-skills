# 优化 commit-push 首轮采集、多 -m 提交与按需加载密钥细则

- target: skills/commit-push
- mode: update
- patch: 20261217-235500-compact-collect-and-multi-m-commit
- risk: medium
- status: proposed

## Intent

优化 `commit-push` 在大改动与常规提交场景的执行轮次与审批体验，不改变任何安全门禁或默认分支二次确认语义：

1. 将首轮只读采集命令改为定长输出（`head -n` 限行 + `--shortstat` 分离统计 staged/unstaged + `remote`/`origin/HEAD` + `.githooks/commit-msg` + `grepom version`），防止数百文件大改动触发输出截断导致多轮重拉，并消除 `grepom --version` 盲猜。
2. 将 `git commit` 模板由 `git commit -m "$(cat <<'EOF' ...)"` 改为单引号多 `-m`（免 `$(...)` 破坏前缀审批及写删临时文件），并在 `SKILL.md` 内联 `grepom scan` 只读预检命令，仅在扫描命中或 `grepom version` 早于 `v0.1.15` 时按需读 `references/secret-scan.md`。
3. 补齐 `references/secret-scan.md` 的 `grepom version` 查询说明，并在 `tests/test_commit_push_contract.py` 增加对应守卫断言。

非目标：不放宽默认分支/共享远程推送前二次确认门禁，不调整冲突处理流程，不增加自进化目录。

## Conflict check

none（不触及 frontmatter、`way2cr`/`way2ship` 边界及任何现有安全门禁；已核对 `skills/commit-push/tests/test_commit_push_contract.py` 全部既有断言与 6800 字节上限）。

## Rationale

基于真实 367 文件大改动提交复盘：原首轮命令无输出上限导致 40 KB 截断丢失 `git log`/`remote`/`untracked`，且缺少 staged/unstaged 统计、`origin/HEAD`、hook 规范与 `grepom version`，迫使多跑 3–4 轮只读探测；`$(cat <<'EOF')` 命令替换破坏 CLI 前缀审批，干净场景强制读完整 `secret-scan.md` 额外消耗轮次与上下文。上述均为结构性冗余，可通过纯减法与定长输出一次解决。

## Files

- `skills/commit-push/SKILL.md`：更新首轮定长只读采集命令、大改动目录聚合提示、多 `-m` 提交模板与按需加载 `secret-scan.md` 规则
- `skills/commit-push/references/secret-scan.md`：在 `grepom 版本边界` 补记 `grepom version` 查询子命令
- `skills/commit-push/tests/test_commit_push_contract.py`：新增定长采集、`grepom version`、多 `-m` 提交及按需加载 `secret-scan.md` 守卫断言

## Validation

- 应用前：`git apply --check --recount skills/commit-push/patches/20261217-235500-compact-collect-and-multi-m-commit/change.patch`
- 应用后：`git diff --check -- skills/commit-push/SKILL.md skills/commit-push/references/secret-scan.md skills/commit-push/tests/test_commit_push_contract.py`
- 单测与门禁：`python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`、`python3 -m unittest discover -s tests -p 'test_*.py'`、`make check-names`、`make check-style`
