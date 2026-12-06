---
id: commit-push
name: commit-push
description: "提交并推送：分析 git 变更、起草提交说明、commit 并 push 到远程。用户要求提交、commit、push、提交并推送时使用。"
---

# 提交并推送

面向用户的输出默认使用简体中文。命令名、路径、代码、状态值与既成术语保持原文。commit message 跟随仓库已有 log 风格（中英均可）。

只看 diff 或逐文件评审交给 `way2cr`；本 skill 负责落 commit 与 push。

默认执行 **commit + push**；若用户只要 commit 或只要 push，按其指示。默认沿用当前分支与 tracking remote；意图不清再问（见「何时问用户」）。

## 收集（按规模分流）

首轮用一条内联只读命令收齐上下文（不依赖外部脚本路径，受限沙盒同样可用；不执行 add/commit/push）：

```bash
git status -sb; echo "---"; git log -3 --oneline 2>/dev/null || true; echo "---"; git diff HEAD --stat 2>/dev/null || true; echo "---"; command -v grepom >/dev/null 2>&1 && echo "grepom: yes" || echo "grepom: no"
```

一次拿齐分支/upstream/ahead-behind、staged/unstaged/untracked/unmerged 路径、近期 commit 风格、改动文件数与总行数以及 `grepom` 可用性，按结果分流：

- **有冲突**（出现 unmerged 状态或处于 merge/rebase/cherry-pick）：进「处理冲突」。
- **仅 push**（工作区干净、HEAD 领先 upstream）：跳过 diff 收集，运行 `git log @{u}..HEAD --oneline` 核对将推送 commits，直接进「提交并推送」的 Push 部分。
- **小改动**（≤15 个文件、总变更 ≤200 行且不含 lockfile/生成物）：只补一条 `git diff HEAD` 收齐完整改动（一次覆盖已暂存+未暂存，不再分开跑两个 diff）；untracked 新文件只看路径，核心新文件按需 `Read` 片段即可。
- **大改动**（>15 文件、总变更 >200 行，或含 lockfile/生成物/vendor/大 JSON/YAML/资源文件）：直接基于首轮 `git diff HEAD --stat` 从统计入手、按路径抽样（整库完整 `git diff` 通读会撑爆上下文）：
  1. 按目录与文件类型分组理解意图，并检查是否混杂多项独立改动。
  2. 只对**核心逻辑文件**抽样少量路径（优先跳过测试与生成文件），跑 `git diff HEAD -U1 -- <path1> <path2>`；单文件 diff 过大时只看局部 hunk。
  3. lockfile、生成物、vendor、大 JSON/YAML、资源文件：**只看路径与是否应纳入提交，不读内容**。
  4. 消息依据：**status + stat + 少量代表性 diff + 文件路径模式** 即可，不要求证明读过每一行。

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

文件名排除挡不住写进代码或配置里的密钥，所以 push 前再扫一次内容：

- 先用 `command -v grepom >/dev/null 2>&1` 探测 `grepom`；有 `grepom` 时，在仓库根把下文命令里的 `git push <参数>` 换成 `grepom push -- <参数>`：先按 gitleaks 规则扫工作区，干净才推，命中即拒推。禁止写成 `grepom push || git push`（会把扫描拦截误判为命令缺失而绕过闸门）。
- **前置只读预检**：凡推送前本就需要用户确认（如默认分支、共享远程或由 `session-wrap` 触发），在提问前先跑与 `grepom push` 同口径的只读 `grepom scan`（配置模式下用 `grepom scan <repo>` 以自动加载 `.grepom.yml` 同级 `gitleaks.toml`；非配置仓用 `grepom scan -p <dir>`，切勿在配置仓用 `-p` 绕过 `gitleaks.toml`）；干净则省略，命中则按下方核验并直接并入本轮推送确认。
- 命中时先逐条读取对应文件与行号上下文完成核验，区分「真密钥/存疑」与「明确误报」，并标明是否本次改动新增，再汇报给用户（只说明值类型或用途，脱敏、不贴明文）：
  - **存在真密钥或存疑**：保持拦截，给出清理或轮换建议，待用户处理，不提供 allowlist 或 `-f` 选项。
  - **全部核验为明确误报**（如示例、占位符、单测假值、模型名）：附每条规则、文件、行号及核验依据请用户确认，并给出**唯一默认推荐**：
    1. **（推荐）写入豁免并正常 `grepom push`**：存在 `.grepom.yml` 同级 `gitleaks.toml` 时按值精确正则追加，否则写入仓内 `.gitleaksignore`；写入后执行不带 `-f` 的 `grepom push` 复验通过再推送；
    2. **备选**：仅本次执行 `grepom push -f`（仅忽略扫描结果，不是 git 强推，不改配置文件），仅在用户针对上述核验结果明确选择后执行。
- 没有 `grepom` 时照常 `git push`，在收尾里写明「未做密钥扫描」。

## 提交并推送

提交说明：1–2 句，说明 **为什么**，不是文件清单；匹配仓库现有 log 风格。HEREDOC 避免引号问题。

**非共享远程且非默认分支**——一条链式命令跑完（add → commit → push → 收尾 status），不等中间结果：

```bash
git add -- <paths> && git commit -m "$(cat <<'EOF'
消息正文。
EOF
)" && git push -u origin HEAD && git status -sb
```

**默认分支或共享远程**（生产、预发、共享分支）——拆成两步：先 `git add + commit`，推送前单独向用户确认，确认后再 `git push -u origin HEAD && git status -sb`。

若无上游或被拒绝，说明原因并停下，等用户决定（强推属于上方「先确认」）。

## 收尾

链式命令已含确认用 `git status -sb`；简短告知：分支、commit 摘要、是否已 push、是否做过密钥扫描。

## 何时问用户

- 变更意图不清（多件事混在一起是否拆分）
- 包含可能不该提交的文件
- push 需要选择 remote/分支且无法从 tracking 判断
- 目标是共享远程（生产、预发、共享分支）或默认分支：推送前单独向用户确认，「提交并推送」的授权只覆盖当次点名的目标
