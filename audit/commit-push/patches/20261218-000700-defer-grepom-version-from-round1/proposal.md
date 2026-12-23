# 首轮采集改回轻量 grepom 存在性探测，避免离线沙箱 5 秒阻塞

- target: skills/commit-push
- mode: update
- patch: 20261218-000700-defer-grepom-version-from-round1
- risk: low
- status: proposed

## Intent

实测发现在无外网沙箱中调用 `grepom version` 会固定等待约 5.0 秒（`real 0m5.013s`），导致首轮只读采集超时转后台并额外消耗一轮等待；而使用 `command -v grepom >/dev/null 2>&1 && echo "grepom: yes" || echo "grepom: no"` 全命令仅需 0.106 秒（48 倍差距）。

将首轮命令改回轻量 `echo "grepom: yes"`，同时保留 `## push 前扫密钥` 与 `references/secret-scan.md` 中关于 `grepom version`（勿用 `--version`）的按需版本排查指引，并更新契约守卫防止后续回归。

非目标：不改变首轮定长输出边界、多 `-m` 提交或任何安全门禁。

## Conflict check

none（不触及任何安全门禁或跨 skill 引用；`SKILL.md` 仍低于 6800 字节上限）。

## Rationale

实跑原始命令的量化证据：
- 含 `grepom version`：`real 0m5.023s`（超过常见 5s 同步等待阈值，触发后台任务）
- 仅 `command -v grepom`：`real 0m0.106s`
- 99% 的常规提交或 `grepom >= v0.1.15` 场景无需在首轮查询版本号，仅扫描异常怀疑版本早于 `v0.1.15` 时再按指引执行 `grepom version`。

## Files

- `skills/commit-push/SKILL.md`：首轮命令将 `grepom version` 改回 `echo "grepom: yes"`
- `skills/commit-push/tests/test_commit_push_contract.py`：更新守卫断言，明确首轮不调用 `grepom version` 且在 `push 前扫密钥` 与 `secret-scan.md` 保留 `grepom version` 指引

## Validation

- 应用前：`git apply --check --recount skills/commit-push/patches/20261218-000700-defer-grepom-version-from-round1/change.patch`
- 应用后：`git diff --check -- skills/commit-push/SKILL.md skills/commit-push/references/secret-scan.md skills/commit-push/tests/test_commit_push_contract.py`
- 单测与门禁：`python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`、`python3 -m unittest discover -s tests -p 'test_*.py'`、`make check-names`、`make check-style`
