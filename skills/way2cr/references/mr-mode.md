# MR/PR 模式细则

入口与门禁在 SKILL.md「四步流程」；本文件是步骤细则。

## 推荐入口：一键准备 `prepare-mr`

优先用单条命令串联解析、主仓定位与 `origin` 校验、`glab`/`gh` 拉元信息与讨论、显式 refspec fetch、`preview` 与 `probe`（需给无 shell 只读 subagent 供稿时追加 `--export-dir <dir>` 导出 `diff.patch` 与 MR HEAD 变更文件）：

```bash
python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> prepare-mr \
  --url "<url>" [--export-dir /tmp/way2cr-mr-<iid>]
```

仅在 `prepare-mr` 不可用或需分步排查时按下方 1–6 逐项执行。

## 分步细则与后续步骤

1. `reviewctl parse-mr --url <url>` → `kind` / `host` / `project` / `iid` / `repo_hint`
2. 用 `repo_hint`（或 URL 里的 project）调 `reviewctl resolve-repo <repo_hint> --mr-url <url>`（或传 `--project <project>`）定位本地仓：优先选择 `codes/` 下的主仓（非 linked worktree），并严格校验 `origin` URL 与目标项目一致；`origin` 不匹配直接报错，无法唯一确定时列出候选由用户选择。
3. 取源/目标分支与既有讨论（环境已注入 `GITLAB_TOKEN` 时直接执行 `glab`，缺失凭据时另行处理，严禁将 token 写入参数、日志或产物）：
   - GitLab 元信息：`glab mr view <iid> --repo https://<host>/<project> -F json`
   - GitLab 既有讨论：`glab mr view <iid> --repo https://<host>/<project> -c`
   - GitHub 元信息：`gh pr view <iid> --repo <project> --json baseRefName,headRefName,title,body`
   - GitHub 既有讨论：`gh pr view <iid> --repo <project> --comments`
   - 审查时对照既有讨论，避免重复报告已回复或已关闭的问题；若在最新 commit 仍未修复，则引用原讨论说明。
   - 同时从 MR/PR 描述、Review Guide 与关键注释中提取**兜底声明与前提假设**清单，交由审查引擎在源码中逐条证伪，不直接采信文字描述。
4. **只 fetch，不 checkout、不 stash**（显式更新远端跟踪分支避免本地 `origin/<target_branch>` 陈旧，并强制覆盖 `refs/code-review/*` 兼容 force-push/rebase）：

```bash
# GitLab
git -C <git_root_abs> fetch origin \
  "+refs/heads/<target_branch>:refs/remotes/origin/<target_branch>" \
  "+merge-requests/<iid>/head:refs/code-review/mr-<iid>"
# GitHub
git -C <git_root_abs> fetch origin \
  "+refs/heads/<target_branch>:refs/remotes/origin/<target_branch>" \
  "+pull/<iid>/head:refs/code-review/pr-<iid>"
```

5. 审查范围：`--from origin/<target_branch> --to refs/code-review/mr-<iid>`（GitHub 用 `pr-<iid>`）。
6. 预览变更列表：

```bash
python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> preview \
  --repo <git_root_abs> --mode range --from origin/<target_branch> --to refs/code-review/mr-<iid>
```

7. 交由用户选定的引擎执行：
   - `builtin`：默认派只读 subagent 在隔离上下文按 `references/builtin-review.md` 审查 `origin/<target_branch>..refs/code-review/*`，并传入提取的 MR 描述/论据清单与既有讨论摘要；执行时按第 7 节效率约束一次列全论据清单、并行批量取证据、按 P0/P1 收窄跨仓核验；复用慢执行体时限定范围并设超时；
   - `claude` / `ocr`：直接使用上述 `origin/<target_branch>..refs/code-review/*` 范围；
   - `codex`：因不得 checkout，走只读 `codex exec --sandbox read-only` 审查上述范围（详见 `references/external-agents.md`）。
8. **可选：MR 临时环境跑测**（替代手工 `git archive` 与全量刷屏跑测）：
   ```bash
   python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> test-mr \
     --repo <git_root_abs> --ref refs/code-review/mr-<iid> --base-ref origin/<target_branch> --format text
   ```
   - 在 `/tmp` 临时目录导出 ref（不动目标仓工作区），自动复用目标仓本地未被跟踪的 `go.sum`；
   - 非 Go 仓库需显式传 `--cmd "<测试命令>"`（`test-mr` 仅自动推断 `go.mod`）。完整日志落盘 `/tmp/way2cr-test-*.log`，终端只输出包级结果与失败摘要；传 `--base-ref` 自动区分新增失败与预存失败。
   - 若 Go 变更包同时落入预存失败（如前序测试 `os.Exit` 中断全包），`test-mr` 会自动提取 diff 涉及的 `Test*` 定向补跑：补跑失败升格为 `new_failures`，无变更测试可补跑时标注 `unverified`（`preexisting_with_unverified_changes`），避免误判通过。
9. **发布评论细则**（经 `SKILL.md` 评论确认门并核对目标 URL/IID 后执行）：
   - 先用评论专用纯 Markdown 模式生成评论文件（省略归档用 YAML frontmatter 并对重复标题行去重，严禁重定向默认 JSON 输出）：
     ```bash
     python3 <skill-root>/scripts/reviewctl.py render \
       --result-json /tmp/way2cr-result.json --meta-json /tmp/way2cr-meta.json --format comment --output /tmp/way2cr-comment.md
     ```
   - GitLab（stdin 重定向传正文，默认 `--resolvable=false` 避免总览评论误阻断「All threads must be resolved」合并门；若用户需要阻断合并再切 `--resolvable=true`）：
     ```bash
     glab mr note create <iid> --repo https://<host>/<project> --resolvable=false < /tmp/way2cr-comment.md
     ```
   - GitHub：
     ```bash
     gh pr comment <iid> --repo <project> --body-file /tmp/way2cr-comment.md
     ```
   - 发布完成（或用户选择不发布）后，清理 `/tmp/way2cr-comment.md` 等 `/tmp/way2cr-*` 临时文件（含 `--export-dir` 快照目录）。

## 附录：`--meta-json` 字段与 `prefs set` 选项

- `render` / `write` 必填的 `--meta-json` 常用字段：`repo`（仓库名）、`mode`（`uncommitted` / `default-branch` / `commit` / `range`）、`change_name`、`branch`、`default_branch`；按模式补 `from` / `to`、`commit`、`mr_url` / `mr_iid` / `title`、`engine` / `provider` / `model`、`guidelines[]`。
- 偏好保存：`reviewctl prefs set [--engine <claude|codex|ocr> --model <model>] [--default-engine <engine>] [--persist-default yes|no]`。
