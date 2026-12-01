# MR/PR 模式细则

入口与门禁在 SKILL.md「四步流程」；本文件是步骤细则。

1. `reviewctl parse-mr --url <url>` → `kind` / `host` / `project` / `iid` / `repo_hint`
2. 用 `repo_hint`（或 URL 里的 project）调 `reviewctl resolve-repo` / `inspect` 定位本地仓；找不到则列出候选或请用户给仓库路径。
3. 取源/目标分支与既有讨论（环境已注入 `GITLAB_TOKEN` 时直接执行 `glab`，缺失凭据时另行处理，严禁将 token 写入参数、日志或产物）：
   - GitLab 元信息：`glab mr view <iid> --repo https://<host>/<project> -F json`
   - GitLab 既有讨论：`glab mr view <iid> --repo https://<host>/<project> -c`
   - GitHub 元信息：`gh pr view <iid> --repo <project> --json baseRefName,headRefName,title`
   - GitHub 既有讨论：`gh pr view <iid> --repo <project> --comments`
   - 审查时对照既有讨论，避免重复报告已回复或已关闭的问题；若在最新 commit 仍未修复，则引用原讨论说明。
4. **只 fetch，不 checkout、不 stash**（单次强制 refspec 避免 force-push/rebase 后复审报错并减少一次网络往返）：

```bash
# GitLab
git -C <git_root_abs> fetch origin <target_branch> "+merge-requests/<iid>/head:refs/code-review/mr-<iid>"
# GitHub
git -C <git_root_abs> fetch origin <target_branch> "+pull/<iid>/head:refs/code-review/pr-<iid>"
```

5. 审查范围：`--from origin/<target_branch> --to refs/code-review/mr-<iid>`（GitHub 用 `pr-<iid>`）。
6. 预览变更列表：

```bash
python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> preview \
  --repo <git_root_abs> --mode range --from origin/<target_branch> --to refs/code-review/mr-<iid>
```

7. 交由用户选定的引擎执行：
   - `builtin` / `claude` / `ocr`：直接使用上述 `origin/<target_branch>..refs/code-review/*` 范围；
   - `codex`：因不得 checkout，走只读 `codex exec --sandbox read-only` 审查上述范围（详见 `references/external-agents.md`）。
8. **发布评论细则**（经 `SKILL.md` 评论确认门并核对目标 URL/IID 后执行）：
   - GitLab（stdin 重定向传正文，默认 `--resolvable=false` 避免总览评论误阻断「All threads must be resolved」合并门；若用户需要阻断合并再切 `--resolvable=true`）：
     ```bash
     glab mr note create <iid> --repo https://<host>/<project> --resolvable=false < /tmp/way2cr-comment.md
     ```
   - GitHub：
     ```bash
     gh pr comment <iid> --repo <project> --body-file /tmp/way2cr-comment.md
     ```
   - 发布完成（或用户选择不发布）后，清理 `/tmp/way2cr-comment.md` 等 `/tmp/way2cr-*` 临时文件。
