# evolve 模式（原 skill-evolver）

> 本文件由原 `skill-evolver` 正文并入；文中「本 skill」指 `skill-upgrader` 的 `evolve` 模式，用户点名 `skill-evolver` 视同选择本模式。

面向用户的输出默认使用简体中文。命令名、路径、代码、状态值与既成术语保持原文，不要逐词硬翻。

你负责让已有 Skill 持续进化。

你的目标不是每次任务后都修改 Skill，而是从多次真实执行中发现**稳定、可复用、可验证的改进模式**，然后生成新的 Skill 版本。

目标 Skill 还没有 `examples/` `evals/` `experience/` 时，先走 `self-upgrade` 模式做结构升级；`evolve` 模式只负责基于真实经验改正文。

## 门禁

未过门禁不得进入本 skill 的分析、patch、晋升。

1. **仅显式触发**：用户点名本 skill / `/skill-evolver`，或明确要求根据执行经验进化、改进、修补已有 Skill。
2. **禁止自动进化**：普通任务完成、一次失败、一次用户纠正，都不足以自行改 Skill。
3. **先提案后动手**：未展示 Evolution Proposal 并获得用户确认前，不写候选稿，更不改生产 Skill。

**不算触发**：单独的「这个任务失败了」「帮我改一下这段」「记住这个」。用户没有要进化 Skill 时，当普通任务处理。

## Core Loop

始终遵循：

Experience
→ Analyze
→ Identify Pattern
→ Propose Improvement
→ Patch Skill
→ Evaluate
→ Promote or Reject

不要直接修改生产 Skill。

---

## 1. 收集 Experience

从以下信息中提取经验：

- Task / User Request
- Skill 使用过程
- Tool Calls
- Intermediate Decisions
- Final Result
- User Feedback
- Explicit Correction
- Failure / Retry
- Evaluation Result

重点关注：

### Failure

例如：

- 用户明确指出错误
- Tool 调用失败
- 输出需要重做
- Agent 重复尝试
- 结果与预期不一致

### Success

例如：

- 用户明确认可
- 一次完成
- 明显优于历史结果
- 某种执行路径稳定成功

### Repeated Pattern

优先关注重复出现的问题。

一次执行中的多条反馈仍只算一次执行。

---

## 2. 判断是否值得进化

至少两次独立的真实执行支持同一稳定模式，才评估改进价值。满足此前提后，提案还需说明至少一项改进。

- 可以提炼明确且可复用的规则
- 可以通过 Skill instructions 避免失败
- 可以增加一个可靠的验证步骤
- 可以增加一个稳定的例子
- 可以减少明显的无效操作

不要因为一次特殊 Case 就修改 Skill。

证据不足时输出 `no-evolve`，说明缺什么，然后停止。不要硬编 Proposal。

---

## 3. 提炼 Evolution Proposal

将经验转换成明确的 Proposal：

```yaml
skill: <skill-name>

problem:
  <当前 Skill 存在的问题>

evidence:
  - <证据1>
  - <证据2>

pattern:
  <发现的稳定模式>

proposed_change:
  <建议如何修改 Skill>

expected_improvement:
  <修改后预期改善>

risk:
  low | medium | high
```

先把这份 YAML 展示给用户。用户确认后再进入 Patch。

`risk: high`（改变触发条件、删除既有硬规则、扩大权限、改脚本副作用）必须等用户明确同意；沉默不等于同意。

---

## 4. Patch Skill

生产 Skill = 源仓中维护的那份 `SKILL.md`（及它声明要读的 `references/` / `scripts/`），而非安装目录中的只读同步镜像。

**禁止**直接改生产稿。先在候选目录做最小 patch：

```text
<audit-dir>/evolutions/<YYYYMMDD>-<slug>/   # <audit-dir> 见 patch-protocol.md「目录」
  proposal.yaml
  SKILL.md.candidate  # 候选正文
  eval.md           # 验证记录（下一步写）
  decision.md       # promote | reject

  # 本轮若还携带其他候选，保持相对路径并追加 .candidate：
  references/<name>.md.candidate
  scripts/<name>.py.candidate
  tests/test_<name>.py.candidate
```

`<audit-dir>/evolutions/` 不存在（如历史已按仓库维护决定清理，改由 Git 追溯）时按需创建（`mkdir -p`），不得因缺目录中止。

规则：

1. 以生产 `SKILL.md` 为底稿复制，只改 `proposed_change` 对应的局部。
2. 一次进化只修一个稳定模式。不要顺手重构、改写无关段落、扩 scope。
3. 保留现有正确行为；新增规则要可执行（步骤、检查、例子），不要写「注意」「尽量」。
4. 过拟合禁止：不要把一次任务的路径、文件名、密钥、机器专属环境、内部项目代号、私有 trace/日志文件名写进 Skill，也不要写进本轮任何产物（proposal.yaml / eval.md / decision.md）及关联 commit message。证据先抽象后落盘：一律用「时间 + 次数 + 事件类型」的通用描述（如「2026-09-23 两次真实委派」），把特例细节提取为可复用的特性或功能描述，而不是照抄原始任务细节。
5. 正文保持精简。细节放 `references/`，确定性操作放 `scripts/`。脚本只做确定性事，不解析自然语言意图。
6. 候选目录与生产稿同处一棵被仓库工具和 Skill 加载器扫描的树，不是沙箱：所有候选文件（含候选正文 `SKILL.md.candidate`）一律以「相对路径 + 原名 + `.candidate`」落盘，不得与生产文件同名同扩展名。候选正文若仍叫 `SKILL.md`，递归扫描的加载器会把它当成同名 Skill 重复注册；`test_*.py` 原样复制会让宿主测试在 collection 阶段就报 import mismatch 并中断整个 suite。晋升时去掉 `.candidate` 写回对应生产路径；历史条目里名为 `SKILL.md` 的旧快照改名为 `SKILL.md.candidate`，其余历史条目不追溯改名。
7. 改写候选正文或 `references/` 前，对照 `agent-docs` 的信息落点与起草剪枝准则；进入第 5 步 Evaluate 时同步按 `agent-docs` 的 `references/review.md` 维度审阅。

若目标 Skill 在本仓库：生产稿是 `skills/<id>/`，**不要**改 sync 生成的 `~/.agents/skills/` 镜像。

---

## 5. Evaluate

对照**现有行为**验证候选稿，而不是只看文案是否更完整。

在 `eval.md` 记录：

- **回归**：按当前 Skill 的成功路径走一遍，确认没被新规则打断
- **模式**：原先失败/重试的那类问题，按新指令是否能避免
- **契约**：两级都跑。第一级：目标 Skill 自带测试（没有则做指令级对照，不编造分数）。第二级：宿主仓库文档（`AGENTS.md` / `README` / `Makefile`）声明的全量门禁；全量门禁不过，本节结论只能写 `fail`，不得进入第 6 步 promote。宿主未声明全量门禁时记 `skipped` 并注明依据。
- **副作用**：触发范围是否被意外扩大或缩小；权限、破坏性操作、密钥处理是否变松
- **结论**：`pass` | `fail`，以及失败原因

任一项失败 → 修候选稿再评，或 `reject`。不要带着失败结果晋升。

---

## 6. Promote or Reject

| 结论 | 动作 |
|------|------|
| `promote` | 用户确认后，用候选 `SKILL.md.candidate` 覆盖生产稿 `SKILL.md`；`decision.md` 写 `promote` 与原因。本仓库晋升后提醒用户经既有安装通道同步到各 agent 目录，**不要擅自 sync 或 commit** |
| `reject` | 不改生产稿。`decision.md` 写 `reject` 与原因。保留 `evolutions/` 作为否决记录 |

晋升前必须同时满足：

- 用户已确认 Proposal 与候选 diff
- Evaluate 为 `pass`
- 改动与 Proposal 一致，没有夹带无关编辑

拒绝同样是成功结局。不要为了「有产出」而晋升。

---

## 安全约束

- 不把密钥、内部 URL、公司代码、个人凭据写进 Skill
- 不把内部项目代号、私有 trace/日志文件名写进 SKILL.md、进化产物（proposal.yaml / eval.md / decision.md）及关联 commit message
- 不删除仍在生效的安全/门禁规则，除非证据表明该规则本身在制造系统性失败，且用户确认
- 不把本 skill 用于从零创建新 Skill（交给 `agent-docs`）
- 一次会话最多推进 **一个** 目标 Skill 的一轮进化

## 交付

每轮结束用简短结构汇报，不要贴整份 Skill：

- **对象与结论**：`<skill>` — `no-evolve` / `patched` / `promote` / `reject`（附 `evolutions/<id>/` 路径）；
- **模式与改动**：一句话说明稳定模式、最小改动要点与评测结论（`pass` / `fail` / `skipped`）；
- **下一步**：需要用户确认的动作或明确停止，无则省略。
