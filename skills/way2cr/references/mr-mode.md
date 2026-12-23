# MR/PR 模式细则

入口与门禁在 SKILL.md「四步流程」；本文件是步骤细则。

## 推荐入口：一键准备 `prepare-mr`

优先用单条命令串联解析、主仓定位与 `origin` 校验、`glab`/`gh` 拉元信息与讨论、显式 refspec fetch、`preview` 与 `probe`（需给无 shell 只读 subagent 供稿时追加 `--export-dir <dir>` 导出 `diff.patch` 与 MR HEAD 变更文件）：

```bash
python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> prepare-mr \
  --url "<url>" --meta-out /tmp/way2cr-<key>-meta.json [--export-dir /tmp/way2cr-<key>-snapshot]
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
   - `builtin`：默认派只读 subagent 在隔离上下文按 `references/builtin-review.md` 审查 `origin/<target_branch>..refs/code-review/*`，并传入提取的 MR 描述/论据清单与既有讨论摘要；
   - `claude` / `ocr`：直接使用上述 `origin/<target_branch>..refs/code-review/*` 范围；
   - `codex`：因不得 checkout，走只读 `codex exec --sandbox read-only` 审查上述范围（详见 `references/external-agents.md`）。
8. **可选：MR 临时环境跑测**（替代手工 `git archive` 与全量刷屏跑测）。由主流程在派出 subagent 后放到后台跑一次；subagent 只写最小探针，不跑包级或全量测试，避免两份测试争抢编译缓存与磁盘：
   ```bash
   python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> test-mr \
     --repo <git_root_abs> --ref refs/code-review/mr-<iid> --base-ref origin/<target_branch> --format text
   ```
   - 在 `/tmp` 临时目录导出 ref，不动目标仓工作区。完整日志落盘 `/tmp/way2cr-test-*.log`，终端只输出包级结果与失败摘要。非 Go 仓库须传 `--cmd "<测试命令>"`。
   - **范围**：传 `--base-ref` 时只跑变更的 Go 包，报告里写明「仅变更包」；公共包或接口变更影响面大时加 `--scope all`。
   - **依赖**：默认离线，只读取本机 Go 模块缓存，私有模块名不会发往代理；`go.sum` 未被跟踪时在临时目录补全。提示缺模块且用户同意联网时加 `--allow-network`，沿用用户自己的 `GOPROXY` / `GOPRIVATE`。
   - **状态**（退出码）：

     | status | 含义与写法 |
     |---|---|
     | `pass`（0） | 通过 |
     | `new_failures`（1） | 基线通过或无此包、MR 失败，可作为 finding 的复现依据 |
     | `preexisting_only`（1） | 失败在基线已存在，不算 MR 问题 |
     | `preexisting_with_unverified_changes`（1） | 变更包被预存失败遮蔽且定向补跑没有结果，写入 `warnings` |
     | `inconclusive`（2） | 超时、缺依赖、磁盘或配额写满，或基线无完整结果。把原因写入 `warnings`，不得报成失败或通过；最多换一次方式重试（缩小 `--cmd` 或加大 `--timeout`） |
9. **过期复查**（输出报告前必跑；`publish` 会在发布前再查一次）：
   ```bash
   python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> check-mr \
     --meta-json /tmp/way2cr-<key>-meta.json --result-json /tmp/way2cr-<key>-result.json
   ```

   | verdict | 处理 |
   |---|---|
   | `fresh` | 继续 |
   | `stale` | 读 `delta.range` 中 `delta.changed_files` 的差异：重核 `recheck` 条目，已修复的删除，并审查新增改动；`delta.available=false` 时重审全量 diff。完成后用 `check-mr --mark-reviewed <head_sha>` 更新审查版本 |
   | `merged` / `closed` | 告知用户现状，由用户决定是否仍要报告或评论 |

   返回 `new_notes` 时重读讨论，删掉他人已提出或作者已答复的条目。
10. **发布评论**（经 `SKILL.md` 评论确认门）：
    ```bash
    python3 <skill-root>/scripts/reviewctl.py --root <workspace-root> publish \
      --meta-json /tmp/way2cr-<key>-meta.json --result-json /tmp/way2cr-<key>-result.json --target mr
    ```
    - 默认只预览：返回目标、接口与正文。把正文和目标 URL 给用户确认后，原命令加 `--yes` 发布；脚本会逐条回读，`posted[].verified` 全为 `true` 才算发布成功。
    - `--target`：`mr` 发一条总评论（默认，不产生待解决线程）；`commit` 发到审查版本的 commit；`inline` 逐条发到 diff 新增行，会产生待解决线程，可能触发「全部线程已解决」合并门。`unanchored` 列出不在新增行上、未发布的条目，须告知用户。
    - `blocked` 表示没有发布或只发布了一部分，按其说明处理；`pending` 非空时先到页面核对，再决定是否重试。
    - 改内容时改 `/tmp/way2cr-<key>-result.json`，再重新预览。只要评论文件、不发布时用 `render --format comment --output /tmp/way2cr-<key>-comment.md`。
    - 正文命中本机禁用词时报错并给出行号。禁用词用 `prefs set --deny <词>` / `--undeny <词>` 维护，只存本机 `prefs.json`，适合放内部站点与私有工具名。
    - 发布完成（或用户选择不发布）后，清理本轮的 `/tmp/way2cr-<key>-*`（含 `--export-dir` 快照目录）与 `test-mr` 返回的 `log_file`；其他 `<key>` 可能是未发布的评论草稿，不动。

## 附录：`--meta-json` 字段与 `prefs set` 选项

- `--meta-json` 由 `prepare-mr --meta-out` 生成（含 `check-mr` / `publish` 必需的 `reviewed_sha`），按需补 `engine` / `model`；非 MR 模式手写时的常用字段：`repo`（仓库名）、`mode`（`uncommitted` / `default-branch` / `commit` / `range`）、`change_name`、`branch`、`default_branch`；按模式补 `from` / `to`、`commit`、`mr_url` / `mr_iid` / `title`、`engine` / `provider` / `model`、`guidelines[]`。
- 偏好保存：`reviewctl prefs set [--engine <claude|codex|ocr> --model <model>] [--default-engine <engine>] [--persist-default yes|no] [--deny <词>] [--undeny <词>]`。
