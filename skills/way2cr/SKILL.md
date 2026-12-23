---
id: way2cr
name: way2cr
description: 多引擎 Git diff / MR / PR 代码审查（原 way-to-cr / solo-code-review）：确认范围后选内置、Claude、Codex 或 OCR 审查并输出 P0~P3 报告。用户要求 code review、审查 MR/PR、评审未提交改动或提交时使用。
license: MIT
---

# way2cr

**Git diff 级代码审查**：先厘清范围与风险，再选方案与模型，输出 `P0~P3` 报告并按需落盘或评论。

架构评审、岗位视角评审、需求/规格符合性评审交给 `role-review`。默认只审查、不改代码；用户明确要求「顺手修」时再改代码。无 diff 的全仓静态扫描直接用 `ocr scan`。

## 调用

```text
/way2cr [repo=<仓库名|仓库路径>] [mode=uncommitted|default-branch|commit] [commit=<hash>] [engine=builtin|claude|codex|ocr] [model=<name>] [provider=<name>] [save=yes|no|plan] [change-name=<slug>]
/way2cr <GitLab/GitHub MR 或 PR URL> [engine=...] [model=...]
```

可选：业务背景 `-b <一句话>` / `-B <md路径>`；审查深度 `effort=low|medium|high`；更换已记住模型时传 `model=` 或说「换模型」。机械步骤统一用 [`scripts/reviewctl.py`](scripts/reviewctl.py)（`--root` 为工作区根）。

临时文件一律命名为 `/tmp/way2cr-<key>-*`：`<key>` 在 MR/PR 模式取 `<仓库名>-mr-<iid>`，其余取 `<仓库名>-<mode>`；清理时只删本轮 `<key>` 的文件。

## 四步流程

### 1. 思考审查内容与范围（范围确认门）

1. **解析目标**：给了 **MR/PR URL** 优先走 `reviewctl prepare-mr --url <url> --meta-out /tmp/way2cr-<key>-meta.json` 与 [references/mr-mode.md](references/mr-mode.md)（一站式定位仓、拉讨论、仅 fetch 至 `refs/code-review/*`、`preview` 与 `probe`）；返回 `notices`（已合并 / 已关闭 / 草稿）时先告知用户再继续；给了仓库名/路径跑 `reviewctl inspect --repo <name>`；都没给时沿用当前对话点名仓库或询问（多命中列 `candidates`）。
2. **范围确认门**（`inspect` 的 `recommendation`）：

| recommendation | 含义 | 下一步 |
|---|---|---|
| `uncommitted` | 仅工作区脏 | 建议工作区未提交审查；仍须用户确认 |
| `default-branch` | 干净且相对默认分支有提交 | 建议 `--from <comparison_ref> --to HEAD`；仍须用户确认 |
| `ask` | 既有未提交又有分支提交 | 必须让用户二选一，禁止默默合并两种 diff |
| `nothing` | 干净且无新提交 | 停止，问是否改审 MR/PR、单个 commit 或其他 ref |

   点名**单个 commit** 时设 `mode=commit`（范围 `-c <hash>`）。
3. **预览与思考重点**：跑 `reviewctl preview --repo <name> --mode <mode>` 提取可审/排除文件与 `AGENTS.md`/`CLAUDE.md`，先梳理高风险点（并发、资源、安全、边界）再向用户简述范围与重点。

### 2. 选择 Review 方案（方案确认门）

跑 `reviewctl probe` 快速探测二进制与 `prefs.json`（选定后再按需 `probe --engine <e>` 查模型），展示可选方案等待选择（范围无歧义时可与第 1 步合并确认）：

| engine | 方案 | 特点与适用场景 |
|---|---|---|
| `builtin` | 内置审查（推荐日常首选） | 零依赖、快；对齐 `AGENTS.md` 与 diff，默认派只读 subagent / 干净上下文以证伪视角审查 |
| `claude` | Claude Code `/code-review` | 复用 Claude Code 订阅与插件/无头命令，适合复杂变更 |
| `codex` | Codex `/review` | 复用 Codex CLI 原生审查或只读 `codex exec` |
| `ocr` | Open Code Review (`ocr`) | 支持 `ocr review` 与 `ocr delegate`（复用当前订阅额度） |

已传 `engine=` 或已有 `default_engine` 且未要求更换时，可一步确认或直接沿用。

### 3. 模型选择与记忆复用 + 执行审查

仅 `claude`、`codex`、`ocr`（原生 `review`）需要选定模型；`builtin` 与 `ocr delegate` 直接使用当前会话模型。

**模型记忆复用规则**（`~/.config/way2cr/prefs.json` 存 `default_engine`、`persist_default`（`save=yes|no`）与引擎模型，严禁写入 key/token）：

1. 用户显式传 `model=`（或 `provider=`）→ 采用并 `reviewctl prefs set --engine <e> --model <m>` 记住；
2. 用户说「换模型」或 `prefs.json` 该引擎无记录 → 展示 `reviewctl probe --engine <e>` 模型列表（支持自定义 ID）→ 选定后 `reviewctl prefs set` 记住；
3. `prefs.json` 已有记录且未要求更换 → 自动复用已记住模型，提示沿用并执行。

**按引擎执行**：

- `builtin` → 按 [references/builtin-review.md](references/builtin-review.md) 执行（同会话刚改完代码或 MR 模式默认派只读 subagent 隔离视角）。
- `claude` / `codex` → 按 [references/external-agents.md](references/external-agents.md) 执行。
- `ocr` → 按 [references/ocr-mode.md](references/ocr-mode.md) 执行；若 `ocr llm test` 失败或用户想复用当前订阅额度，改走 [references/delegate-mode.md](references/delegate-mode.md)。

### 4. 分级出报告、可选落盘与可选发布 MR/PR

1. **逐条复核并分级**：任何引擎的结果都先当候选，按 [references/builtin-review.md](references/builtin-review.md) 第 6 节逐条复核后整理为统一 JSON，按 `P0`（阻断/安全/数据损坏）~`P3` 分级（`priority > severity > 启发式`）；P0/P1 必填 `evidence`，返回的 `missing_evidence` 须为空。
2. **过期复查（仅 MR/PR）**：输出报告前跑 `reviewctl check-mr`；`stale` 时只重核 `recheck` 条目与 `delta`，处理步骤见 `mr-mode.md` 第 9 步。
3. **对话输出**：仅输出 `reviewctl render` / `write` 返回的 `summary` 与落盘路径；无发现须先过跨文件与论据核验门禁再报 `No findings.`。
4. **可选落盘**：未传 `save=` 且无 `persist_default` 默认 `save=no`（仅 `reviewctl render --format summary`，字段见 `mr-mode.md`）；需落盘（`save=yes`/`plan`、上游 flow 或确认）时跑 `reviewctl change-name` 与 `reviewctl.py --root <workspace-root> write --result-json ... --meta-json ... [--plan-md ...]`，写入 `docs/reviews/{YYYY-MM-DD}/{change-name}/`（`raw.json`/`review.md`/`summary.md` 及可选 `plan.md`）并更新 `docs/reviews/INDEX.md`。
5. **MR/PR 评论确认门**：仅 MR/PR 模式询问发布；用 `reviewctl publish --target mr|commit|inline` 预览（默认不写远端），用户确认目标与内容后加 `--yes` 发布并核对 `verified`，见 `mr-mode.md` 第 10 步（已注入 `GITLAB_TOKEN` 直接调用，严禁泄露 token、严禁编造凭据）。
6. **修复提示（可选）**：有 findings 时提示可选修复（指定条目、仅 `P0/P1` 或只读）；无 findings 时省略。用户明确确认修复范围后再改代码（仅本地改动与验证，git commit/push 另确认）；复杂根因衔接 `way2fix`。

## 边界与自进化

- 只读边界：默认仅审查不改代码；目标仓不执行 `checkout` / `stash` / `reset`；MR/PR 只用 `refs/code-review/*`。
- 审查效率：所有引擎遵循 [references/builtin-review.md](references/builtin-review.md) 第 7 节（并行取证、按优先级收窄、慢执行体设超时）。
- 交付前对照 `evals/cases.yaml` 自检；经验沉淀与正文演进走 `skill-upgrader`（单次失败不直接改本文件）。
