---
id: commit-push
name: commit-push
description: "提交并推送：分析 git 变更、起草提交说明、commit 并 push 到远程。用户要求提交、commit、push、提交并推送时使用。"
---

# 提交并推送

面向用户的输出默认使用简体中文。命令名、路径、代码、状态值与既成术语保持原文。commit message 跟随仓库已有 log 风格（中英均可）。

只看 diff 或逐文件评审交给 `way2cr`；本 skill 负责落 commit 与 push。

意图映射：明确「提交并推送 / commit and push / 推到远端」走 **commit + push**；仅说「提交 / commit」默认只落本地 commit（不自动 push，完事提示可继续 push）；仅说「push / 推送」只走 Push。`<remote>` 沿用 tracking remote（无 upstream 且单 remote 取该 remote，多 remote 时问）。

## 收集（按规模分流）

首轮一条只读命令收齐上下文（不执行 add/commit/push）：

```bash
git status -sb; echo "---"; git log -3 --oneline 2>/dev/null || true; echo "---"; (git diff HEAD --stat 2>/dev/null || git diff --cached --stat 2>/dev/null || true); echo "---"; for f in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply; do [ -e "$(git rev-parse --git-path "$f" 2>/dev/null)" ] && echo "op:$f"; done; command -v grepom >/dev/null 2>&1 && echo "grepom: yes" || echo "grepom: no"
```

按首轮输出分流：

- **有冲突**（出现 unmerged 状态或处于 merge/rebase/cherry-pick）：进「处理冲突」。
- **仅 push**（工作区干净、HEAD 领先 upstream）：跳过 diff 收集，运行 `git log @{u}..HEAD --oneline` 核对将推送 commits，直接进「提交并推送」的 Push 部分。
- **小改动**（≤15 个文件、untracked ≤15、总变更 ≤200 行且无 lockfile/生成物）：补一条 `git diff HEAD`；untracked 新文件只看路径，核心文件按需读片段。
- **大改动**（>15 文件、untracked >15、总变更 >200 行，或含 lockfile/生成物/vendor/大 JSON/YAML/资源文件）：基于首轮 `git diff HEAD --stat` 从统计入手、按路径抽样：
  1. 按目录与文件类型分组理解意图，检查是否混杂独立改动。
  2. 只对**核心逻辑文件**抽样跑 `git diff HEAD -U1 -- <path1> <path2>`；大文件只看局部 hunk。
  3. lockfile、生成物、vendor、大 JSON/YAML、资源文件：**只看路径与是否应纳入提交，不读内容**。
  4. 消息依据：**status + stat + 抽样 diff + 路径模式**，不强求通读。

## 处理冲突

检测到 unmerged paths 或 merge/rebase/cherry-pick 进行中时，先读 [references/conflicts.md](references/conflicts.md)：用 `scripts/commit_push_context.sh --conflicts` 盘点（脚本路径不可达时改用 `git diff --name-only --diff-filter=U` 与 `grep -n '^[<=>]\{7\}'`），按**追加型** / **语义型** / **危险型**分流解决，按路径 `git add -- <paths>`（整体 `git add -A` 和盲取一侧都会吞掉另一侧）。
做完的标志：`git ls-files -u` 与 `git diff --check` 均无输出、无冲突标记；冲突处理不会自动获得推送授权。

## 安全默认

安全默认：沿用现有 git config 与 hooks；路径级暂存；每次新建 commit；普通 `git push`（可用时经 `grepom push` 先扫密钥）；只在确有变更时提交；密钥类文件留在提交之外。

以下情况先确认——用户明确要求才做，并先说明风险：

- **改写或丢弃历史**：`push --force`、hard reset 等破坏性命令；目标是 `main`/`master` 时即便用户要求也先警告。
- **`commit --amend`**：仅当用户明确要求且 HEAD 由你在本会话创建、尚未 push、amend 非因 hook 失败。hook 失败时修好问题后 **新建** commit。
- **跳过 hooks**（`--no-verify` 等）。
- **修改 git config**。
- **提交疑似密钥文件**（`.env`、`credentials.json` 等）：用户点名要提交也先警告。

## 暂存

- 全部目标文件均已暂存且工作区无 unstaged / untracked 文件时，直接 `git commit`，跳过重复的 `git add`。
- 用路径级 `git add -- <paths>`（`git add -A` 容易带入无关或敏感文件）。
- 提交前过一遍 untracked 清单，排除 `.env`、密钥、大产物。
- 排除浏览器调试产物：`page-*.png` / `*screenshot*.png`、`trace.zip`、`playwright-report/`。

## push 前扫密钥

- 用 `command -v grepom >/dev/null 2>&1` 探测；有 `grepom` 时，在仓库根把下文命令里的 `git push <参数>` 换成 `grepom push -- <参数>`（干净才推，命中拒推）。禁止写成 `grepom push || git push`（会绕过拦截）。
- 推送前需确认或扫描命中时，读 [references/secret-scan.md](references/secret-scan.md) 完成前置只读预检、逐条核验与误报豁免（真密钥保持拦截，绝不默认 `-f`）。
- 没有 `grepom` 时照常 `git push`，在收尾里写明「未做密钥扫描」。

## 提交并推送

提交说明：1–2 句，说明 **为什么**，不是文件清单；匹配仓库现有 log 风格。HEREDOC 避免引号问题。

**非共享远程且非默认分支**（获 push 授权时）——一条链式命令跑完（有 `grepom` 在 `git rev-parse --show-toplevel` 仓库根用 `grepom push --`，无 `grepom` 用 `git push`）：

```bash
git add -- <paths> && git commit -m "$(cat <<'EOF'
消息正文。
EOF
)" && grepom push -- -u <remote> HEAD && git status -sb
# 无 grepom 时把 grepom push -- 替换为 git push
```

**默认分支或共享远程**（生产、预发、共享分支）——拆成两步：先 `git add + commit`，推送前单独向用户确认，确认后再于仓库根 `grepom push -- -u <remote> HEAD && git status -sb`（无 `grepom` 用 `git push`；默认分支优先 `git symbolic-ref refs/remotes/<remote>/HEAD`，否则 `main`/`master`）。

若无上游或被拒绝，说明原因并停下，等用户决定（强推属于上方「先确认」）。

## 收尾

链式命令已含确认用 `git status -sb`；简短告知：分支、commit 摘要、是否已 push、是否做过密钥扫描。

## 何时问用户

- 变更意图不清（多件事混在一起是否拆分）
- 包含可能不该提交的文件
- push 需要选择 remote/分支且无法从 tracking 判断
- 目标是共享远程（生产、预发、共享分支）或默认分支：推送前单独向用户确认，「提交并推送」的授权只覆盖当次点名的目标（仅用户显式以 `/way2ship` 触发且未命中高风险硬闸时，常规默认分支可沿用其一次性授权跳过二次确认；密钥扫描与冲突门禁一律保留）
