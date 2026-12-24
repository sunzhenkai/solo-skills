# 工作流（update / self-upgrade 共用）

## 工作流（两模式共用）

复制并勾选：

```text
Progress:
- [ ] 模式门禁（update | self-upgrade | evolve→evolve.md | abort→create）
- [ ] 定位并完整读取现有 SKILL.md
- [ ] 前置判断（意图 / 冲突 / 合理性）
- [ ] 写 proposal.md（尚未改生产文件）
- [ ] 判定风险，在独立 worktree 起草并通过测试
- [ ] 从草稿生成 change.patch，在目标工作区正向 git apply --check
- [ ] 风险门禁确认（medium/high）
- [ ] git apply + 复验
- [ ] 写 result.md
```

### 1. 模式门禁与定位

锁定模式与 `<skill-dir>`。目标不存在或名称不唯一时先询问。

先用 `git -C "<skill-dir>" rev-parse --show-toplevel` 与受管快照标记（如 `.vault-owned`）判托管类型：无 Git 根但命中受管快照标记时，直接切入 [vault-protocol.md](vault-protocol.md)，不再读完 Git patch 文档后撞停。

### 2. 提案

先完成前置判断，再写本轮 `proposal.md`。一次 patch 只解决一个内聚问题；`self-upgrade` 可将「补齐三目录 + 注入」视为同一内聚问题，但不要夹带无关正文重写。

凡涉及改动 `SKILL.md` 正文、`description` 或 `references/`（非纯拼写/格式修正），起草改动内容前须对照 `agent-docs` 的「选择信息落点」与「起草与剪枝」准则（信息阶梯、SSOT、删除测试、共置与防单案例过拟合）。

### 3. 风险

| 风险 | 典型改动 | 应用门禁 |
|------|----------|----------|
| `low` | 错别字、链接、示例、不改变行为的澄清；幂等补齐空 README/`.gitkeep` | 用户已明确要求落地且 patch 校验通过后可直接应用；仅求建议时先展示 diff 待确认 |
| `medium` | 工作流、输出契约、多文件行为；标准 `self-upgrade`（追加注入 + 建目录） | 展示摘要与 diff，获得用户明确确认 |
| `high` | 触发条件、权限、副作用、安全门禁、删除能力、大范围重写 | 展示风险与 diff，获得用户明确确认 |

不确定时提高一级。用户已明确批准**具体改动内容**可视为已通过对应门禁；笼统的「优化一下」不算批准中高风险 diff。标准 `self-upgrade` 默认至少 `medium`。

### 4. 隔离起草与测试

创建本轮 patch 目录与 `proposal.md`，再在独立 worktree 起草。此时不得编辑目标生产文件。

从目标工作区根执行 `git worktree add --detach "<draft>" HEAD`。先核对草稿基线与目标文件一致。若有影响本轮的未提交改动，先在草稿中还原这些改动并仅在草稿暂存为基线。无法隔离时停止，不覆盖或夹带已有改动。

只在草稿中修改提案列出的文件，保持改动未暂存。新增文件先在草稿根执行 `git add -N -- <新增文件…>`，让空文件和其他新文件都进入 diff。

改动规则时检索引用方，按提案同步更新目标 Skill 内的引用，已有契约测试时补相应断言。对未获授权的其他 Skill，只列出影响。已获授权的其他 Skill 各建独立 patch，在各自提案的 Conflict check 中互相注明。

在草稿根完成以下检查，全部通过后才生成 patch。

- 核对 `SKILL.md` frontmatter 合法且 `name` 与目录名一致；引用路径存在；无隐私泄露；未改镜像目录或历史 `patches/`。改动涉及提示词或流程正文时，按 `agent-docs` 的 `references/review.md` 维度自审触发、执行闭环、SSOT 与沉积/膨胀，确认无新引入的文档缺陷。
- 跑目标 Skill 自带测试、提案的验收项（如体量限制）和宿主仓声明的门禁（如 `make check-names`、`make check-style`、仓级测试）。`self-upgrade` 另核对 [self-upgrade.md](self-upgrade.md)「Final Validation」的内容项，应用和结果记录留到第 6、7 步。
- 用 `git diff --check -- <生产文件…>` 检查空白。下文 `<生产文件…>` 均逐项列出提案中的仓库根相对路径，排除审计文件。

### 5. 校验与门禁

patch 必须：只含 proposal 声明的改动；上下文足以精确应用；新文件保留 Git 生成的 `new file mode`（空文件没有 `/dev/null` 行）；不含 patch 目录自身、临时文件或同步镜像。

从目标工作区根执行，使用草稿的绝对路径和本轮 patch 路径。

```bash
git -C "<draft>" diff --binary --default-prefix -- <生产文件…> > "<audit-dir>/patches/<patch-id>/change.patch"
git apply --check --recount "<audit-dir>/patches/<patch-id>/change.patch"
```

核对 diff 与提案、已测草稿一致。必须在未应用的目标工作区正向校验，反向 `-R` 不能替代。通过后按第 3 步完成对应风险确认。

首次应用前测试或校验失败，保留同一提案，回第 4 步修草稿并重测，再生成 patch。等待期间基线或 diff 变化也要重走校验与确认。

### 6. 应用与复验

在目标工作区根执行。

```bash
git apply --recount "<audit-dir>/patches/<patch-id>/change.patch"
git diff --check -- <生产文件…>
```

逐项核对实际文件（含新增和删除）与已测草稿一致，复跑第 4 步的测试、验收项和宿主仓门禁。

### 7. 写结果

写 `result.md`，分列草稿测试与应用后复验。应用或复验失败则 `status: failed`，保留证据并停止；修复必须**新** patch 目录。

不要自动 sync、commit 或 push。

---
