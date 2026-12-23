---
id: commit-push
name: commit-push
description: "提交并推送：分析 git 变更、起草提交说明、commit 并 push 到远程。用户要求提交、commit、push、提交并推送时使用。"
---

# 提交并推送

简体中文输出；命令、路径、代码与术语保持原文。commit message 跟随仓库 log 风格。只看 diff 或逐文件评审交给 `way2cr`；本 skill 负责 commit 与 push。

意图：明确「提交并推送 / commit and push / 推到远端」走 **commit + push**；仅说「提交 / commit」默认只落本地 commit（不自动 push，完事提示可继续 push）；仅说「push / 推送」只走 Push。`<remote>` 沿用 tracking remote（无 upstream 且单 remote 取该 remote，多 remote 时问）。

## 收集（按规模分流）

首轮一条定长只读命令收齐上下文（防截断，不执行 add/commit/push）：

```bash
git status -sb | head -n 25; git diff --cached --shortstat; git diff --shortstat; git ls-files --others --exclude-standard | head -n 20; echo "---"; git log -3 --oneline 2>/dev/null; git remote -v | head -n 4; git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null; echo "---"; (git diff HEAD --stat 2>/dev/null || git diff --cached --stat 2>/dev/null) | head -n 25; echo "---"; for f in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply; do [ -e "$(git rev-parse --git-path "$f" 2>/dev/null)" ] && echo "op:$f"; done; head -n 3 .githooks/commit-msg 2>/dev/null; command -v grepom >/dev/null 2>&1 && echo "grepom: yes" || echo "grepom: no"
```

按首轮输出分流：

- **有冲突**（unmerged 或 merge/rebase/cherry-pick 中）：进「处理冲突」。
- **仅 push**（干净且领先 upstream）：跳过 diff 收集，`git log @{u}..HEAD --oneline` 核对后直走 Push。
- **小改动**（≤15 文件、untracked ≤15、总变更 ≤200 行且无 lockfile/生成物）：补一条 `git diff HEAD`；untracked 只看路径，核心文件按需读片段。
- **大改动**（>15 文件、untracked >15、总变更 >200 行，或含 lockfile/生成物/vendor/大 JSON/YAML/资源文件）：基于首轮 `git diff HEAD --stat` 从统计入手、按路径抽样：
  1. 按目录分组理解意图（截断时 `git diff HEAD --name-only | cut -d/ -f1-2 | sort | uniq -c | sort -rn | head -n 20`），检查是否混杂独立改动。
  2. 只对**核心逻辑文件**抽样 `git diff HEAD -U1 -- <path1> <path2>`；大文件只看局部 hunk。
  3. lockfile、生成物、vendor、大 JSON/YAML、资源文件：**只看路径与是否应纳入提交，不读内容**。
  4. 消息依据：**status + stat + 抽样 diff + 路径模式**。

## 处理冲突

检测到冲突或 merge/rebase/cherry-pick 时先读 [references/conflicts.md](references/conflicts.md)：用 `scripts/commit_push_context.sh --conflicts`（不可达时用 `git diff --name-only --diff-filter=U` 与 `grep -n '^[<=>]\{7\}'`），按**追加型** / **语义型** / **危险型**解决并按路径 `git add -- <paths>`。完成标准：`git ls-files -u` 与 `git diff --check` 无输出、无冲突标记；冲突处理不会自动获得推送授权。

## 安全默认

安全默认：沿用现有 git config 与 hooks；路径级暂存；每次新建 commit；普通 `git push`（可用时经 `grepom push` 先扫密钥）；只在确有变更时提交；密钥类文件留在提交之外。

以下情况先确认——用户明确要求才做，并先说明风险：

- **改写或丢弃历史**：`push --force`、hard reset；目标 `main`/`master` 时即便要求也先警告。
- **`commit --amend`**：仅当用户明确要求且 HEAD 由你在本会话创建、尚未 push、amend 非因 hook 失败。hook 失败时修好问题后 **新建** commit。
- **跳过 hooks**（`--no-verify` 等）、**修改 git config**。
- **提交疑似密钥文件**（`.env`、`credentials.json` 等）：点名提交也先警告。

## 暂存

- 全部目标文件均已暂存且无 unstaged / untracked 时直接 `git commit`，跳过重复的 `git add`。
- 路径级 `git add -- <paths>`（不用 `git add -A`）；排查 untracked 中的 `.env`、密钥、大产物与调试产物（`page-*.png`、`*screenshot*.png`、`trace.zip`、`playwright-report/`）。

## push 前扫密钥

- 用 `command -v grepom >/dev/null 2>&1` 探测；有 `grepom` 时在仓库根把下文命令里的 `git push <参数>` 换成 `grepom push -- <参数>`（禁止写成 `grepom push || git push`）。
- 推送前需确认时先在仓库根跑只读预检（配置仓 `grepom scan <repo>`，非配置仓 `grepom scan -p .`）；仅在命中或 `grepom version` 早于 `v0.1.15` 时读 [references/secret-scan.md](references/secret-scan.md) 核验与豁免（真密钥拦截，不默认 `-f`）。
- 无 `grepom` 照常 `git push`，在收尾里写明「未做密钥扫描」。

## 提交并推送

提交说明：1–2 句说明 **为什么**，跟随仓库 log 风格；用单引号多 `-m`（免 `$(cat <<'EOF')` 破坏前缀审批及写删临时文件）。

**非共享远程且非默认分支**（获 push 授权时）——一条链式命令跑完（有 `grepom` 在仓库根用 `grepom push --`）：

```bash
git add -- <paths> && git commit -m '首行摘要' -m '变更原因。' && grepom push -- -u <remote> HEAD && git status -sb
# 无 grepom 时把 grepom push -- 替换为 git push
```

**默认分支或共享远程**（生产、预发、共享分支）——拆成两步：先 `git add + commit`（有 `grepom` 同轮预检），推送前单独向用户确认，确认后再于仓库根 `grepom push -- -u <remote> HEAD && git status -sb`（默认分支优先 `git symbolic-ref refs/remotes/<remote>/HEAD`，否则 `main`/`master`）。

若无上游或被拒绝，说明原因并停下，等用户决定。

## 收尾

简短告知：分支、commit 摘要、是否已 push、是否做过密钥扫描。

## 何时问用户

- 变更意图不清、含疑似不该提交文件，或无法从 tracking 确定 remote/分支
- 目标是共享远程（生产、预发、共享分支）或默认分支：推送前单独向用户确认（仅用户显式以 `/way2ship` 触发且未命中高风险硬闸时，常规默认分支可沿用其一次性授权；密钥扫描与冲突门禁保留）
