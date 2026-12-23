# task 系列：动态任务轨道与使用方式

规则真源在 `skills/taskrail/` 和 `skills/taskflow/`；本页是给人读的使用说明。契约总真源：[taskrail contract](../../skills/taskrail/references/contract.md)。

task 系列解决四件事：**任务有可持续更新的文档**、**代码在真正的 git worktree 中隔离**、**环节按证据动态选择**、**完成必须由验证与知识收口证明**。

## 1. 两个 Skill 的分工

| Skill | 职责 |
|---|---|
| `taskrail` | 唯一编排入口：workspace 绑定、意图与 criterion、动态 references、自动拆分、父子任务、恢复、验证、总结与归档 |
| `taskflow` | 代码执行与隔离：为每个修改仓准备 git worktree；按选择走 direct 或 OpenSpec；滚动实施、提交和留下证据 |
| `role-review` | 按需的岗位化只读评审，不是每个任务的固定环节 |

固定主干只有：**目标与 criterion → 当前最小计划 → 动态 references → verify → close**。中间没有 `skip/full` 两条固化流程。

```mermaid
flowchart LR
  I[意图与 criterion] --> P[当前最小 PLAN]
  P --> R{router<br/>按证据选择}
  R --> E[explore / diagnose] --> R
  R --> G[grill / design / approve] --> R
  R --> D[decompose<br/>切片或 subtasks] --> R
  R --> X[taskflow execute<br/>direct 或 OpenSpec] --> R
  R --> V[verify<br/>判据、回归、集成]
  V -->|问题或新证据| R
  V -->|全过| C[close<br/>SUMMARY、通知、归档]
```

## 2. 四个相互独立的选择

| 维度 | 可选动作 | 判断依据 |
|---|---|---|
| 当前 reference | explore、diagnose、grill、design、approve、decompose 等的 enter / skip / reopen | 当前最关键不确定性、已有产物和失效证据 |
| 交付结构 | 不拆、切片、子任务 | 是否必须原子落地、能否按契约独立实施验证、交付节奏与集成边界 |
| 执行适配器 | direct、OpenSpec | 是否需要正式 change / 长期 spec / 跨会话编排产物，而不是任务看起来大不大 |
| 确认方式 | human、goal | human 在意图、实施方案等停点明确确认；goal 简要复述并按需异源审；不改变路由和执行方式 |

所有 git 代码修改默认都使用任务 worktree。`direct` 不等于“直接在源仓改”，`goal` 也不等于“自动 OpenSpec”。

## 3. workspace 与任务目录

workspace 是统一规划根，可以是多项目工作目录，也可以本身就是项目仓库；项目 checkout 可在 workspace 内外。

```text
<workspace>/
├── tasks/
│   ├── INDEX.md                       # 派生索引，不手改状态
│   ├── ongoing/<task-id>/
│   │   ├── TASK.md                    # 热状态：目标、criterion、当前/下一动作、repo 与产物指针
│   │   ├── PLAN.md                    # 当前最小计划与验证策略
│   │   ├── ROADMAP.md                 # 仅拆分：依赖、交付边界、集成项
│   │   ├── context/current.md         # 当前有效事实、假设与认知状态
│   │   ├── context/sources.md         # 按需：证据索引
│   │   ├── design/                    # 按需：grill、契约、ADR、设计
│   │   ├── reviews/                   # 按需：approve / review
│   │   ├── evidence/                  # 按需：复现、测试、集成证据或指针
│   │   ├── decisions.md               # 决定与 superseded 关系
│   │   ├── history.md                 # 冷历史：路由、状态迁移、更正
│   │   ├── SUMMARY.md                 # close 产出
│   │   └── subtasks/<child-id>/       # 子任务，结构同父；只拆一层
│   └── archive/<yyyy-mm-dd>/<task-id>/
├── openspec/                          # 仅 OpenSpec：driver 与子 changes
└── worktrees/<task-id>/<repo-id>/     # 每个修改仓的 git worktree
```

进度只认对应真源：

- `current_ref` 是当前动作，不是完成百分比。
- direct 看 PLAN checkbox；OpenSpec 看 change checkbox。
- 父子结构看 ROADMAP 与子 TASK，不在父 driver 再抄一份进度。
- INDEX 由脚本重建，不是第二状态源。

## 4. 日常使用

```text
taskrail <一句话目标>          # 新任务，默认 human
taskrail goal: <一句话目标>    # 新任务，goal 确认方式
taskrail intent <一句话目标>   # 只做意图确认；无任务目录时只在对话里复述
taskrail resume [task-id]      # 校核并恢复；拆过的任务取下一就绪项
taskrail explain [task-id]     # 只读解释当前环节、跳过/重入理由和下一动作
taskrail list                  # 查看任务索引
```

### 例 A：明确小改，direct

“把按钮文案‘提交’改成‘保存’，并跑相关测试。”

默认 human 的可能路径：只读目标处 → 写三四行「开工前提」和最小 PLAN，与意图、criterion 一起复述，等一次确认 → 跳过 explore / diagnose / grill / design / approve / decompose → 在任务 worktree 走 direct → 验证 → close。不会仅因步骤少就跳过测试，也不会创建 driver。

### 例 B：原因不明的失败，先 diagnose

“最近导出经常超时，帮我修好。”

默认 human 下，意图确认后先固定版本、输入和环境，留下复现与基线 → 证明原因 → 必要时 explore 或 grill → 形成并确认实施方案 → 实施 → 回归与性能对比。改动小不能作为跳过根因证据的理由；连续失败没有新证据时会换动作，而不是盲试。

### 例 C：跨项目需求，自动 subtasks + 按需 OpenSpec

“让 Web 可以下载后台异步生成的报表，两边分别验收，最后跑通主流程。”

可能路径：先明确共享契约和总判据 → `decompose` 写 ROADMAP，按用户可见的能力拆出 pending 子任务和父集成项 → 首个子任务用最小样例在两个仓之间真实调通契约，按实测结果冻结 → 再按依赖激活其余子任务 → 每个子任务独立选择 direct 或 OpenSpec、各自有 worktree → 全部子任务 done 后父任务做跨仓集成和总判据验证。

有代码依赖不必然只能切片：必须同次原子落地的放在同一任务分支做切片；能按冻结契约独立交付的可作为有依赖子任务。子任务内部再拆只能是切片。

### 例 D：继续与解释

`resume` 先跑 `reconcile`，再核对任务、ROADMAP、worktree 和 driver 身份。默认只读热状态和当前 reference 所需产物；不会把全部历史、兄弟子任务和原始日志灌回上下文。`explain` 只读说明为什么在当前环节、哪些环节已跳过或重入、接下来做什么。

## 5. 动态 references 怎么选

| 信号 | 动作 |
|---|---|
| 改点、依赖、约束或影响面未知 | explore；已有当前 commit 证据可跳过 |
| bug、性能或 flaky 原因未证明 | diagnose；明确文案 / 配置错误可跳过 |
| 多个方案有实质外部取舍或约束冲突 | grill；普通可逆选择直接决定 |
| 契约、数据、架构或迁移变化 | design；完全沿用现有模式可跳过 |
| 用户要求审批、难逆高风险、出错后果为高或重要外部行为变化 | approve；普通可逆且用户未要求可跳过 |
| 多交付、多项目、增量反馈或一次难回归 | decompose；一个连贯改动可跳过 |
| 用户 / 方案明确要求独立评审，或观感交付验收 | review；常规代码任务默认跳过，不自动触发 code review 或 way2cr |
| 实施产物就绪 | verify，代码任务不可跳过 |
| 验证全过 | close，不可跳过 |

每个 reference 都有进入条件、跳过条件、所需输入、产出、完成门和重入规则。重入只修订受影响产物；相同输入没有新证据时不得重复完整动作。

### 开工前提

进入 execute 前，PLAN「开工前提」要写清五件事；小任务每项一行。缺项、占位、未核实的前提或未处理的 `U-n` 都会被 `task_state.py` 拒绝：

| 项 | 要回答的问题 |
|---|---|
| 验收对照 | criterion 的每条要求由哪一步实现、怎么验证 |
| 关键前提 | 哪些事实错了就要改方案，实测出处在哪；没有出处先做最小实验 |
| 基线 | 按哪个 commit 设计和修改，落后远端多少 |
| 出错后果 | 低还是高；涉及资金 / 计费、批量写入、流量放大、权限安全的为高，须先经 approve |
| 带入未决 | 仍未解决的 `U-n` 为何不阻塞本次实施 |

写法见 [plan](../../skills/taskrail/references/plan.md)。脚本只能检查是否填写，内容是否真实仍靠执行者给出出处。

## 6. worktree 的实际行为

每个必须修改的仓库都由同一入口准备：

```bash
python3 <taskflow>/scripts/prepare_worktree.py <workspace> <task-id> <repo-id> <source-repo> [--base <ref>] [--fetch] [--json]
```

- 分支为 `task/<task-id>`，每个仓库各有一个同名但相互独立的任务分支；传入子任务路径 `<parent>/subtasks/<child>` 时映射为目录 `worktrees/<parent>--<child>/<repo-id>/` 与分支 `task/<parent>--<child>`，避免跨父任务同名子任务撞车与 git 分支前缀冲突；传入 `<parent>/integration` 与多个 `--integrate <branch>` 时，在 `worktrees/<parent>--integration/<repo-id>/` 隔离合并多子任务分支验收（冲突自动 `merge --abort` 并返回冲突文件）。
- 新建 worktree 不包含源仓 gitignored 的 `.env`、`node_modules` / `.venv`；运行测试前检查缺口并按项目脚本初始化，不自动复制源仓未提交改动。
- 默认基线是有效 `origin/HEAD`，否则 `HEAD`；默认不联网，首次创建与 verify 前传 `--fetch` 更新远端引用。返回基线 commit、落后远端的提交数，以及源仓 checkout 是否就是该基线。
- 注册表在 `worktrees/<task-id>/registry.json`，用于多仓登记和崩溃恢复。
- 干净已有 worktree 可恢复；脏 worktree、source / branch 身份冲突、未登记同名分支会非零退出并保留现场。
- 源 checkout 的分支和未提交修改保持原样；未提交输入不会自动复制。
- 只有 worktree 位于 source 内时才写 `.git/info/exclude`，不改项目 `.gitignore`。
- 不自动 push、合默认分支或清理 worktree。

非 git 目录或用户明确要求就地修改才可例外，并须记录决定与证据。

## 7. direct 与 OpenSpec

### direct

按 TASK / PLAN 的当前步骤实施，不建 driver，不走 handoff 门。适合不需要正式 OpenSpec 产物的任务；仍需 worktree、验证和 close，命中大型项目 / 重大改动 / 架构调整时同样须经 approve 放行（`task_state.py` 机械检查 `design/` 批准、`PLAN.md` 开工前提与实施确认）。human 进入实施前当前 PLAN 必须已确认，goal 需已简要复述。

### OpenSpec

只有该路径在创建 driver 前运行：

```bash
python3 <taskflow>/scripts/check_handoff.py <workspace> <task-path>
```

新任务要求 `status: active`、`execution: openspec`、执行相关的 `current_ref`、非空 criterion 和匹配的 driver。需要 approve 时读取批准文件；router 判定无需 approve 时，交接节必须写 `批准：not-required: <具体理由>`。旧 `handed-off + phase` 任务仍可兼容校验。

driver 和子 changes 都在 workspace；子 change 按依赖滚动展开，全勾、`validate --strict`、提交和评审校核完成后才归档。**driver 归档后仍回 taskrail verify / close，不直接 done。**

## 8. human、goal 与停点

- human：新意图形成或变更后等明确确认；首次 execute 前或实施方案实质变化后再次等明确确认；低风险任务（未命中 design / approve / decompose、出错后果为低、可用 git 还原、不涉公共契约 / schema / 迁移 / 共享配置 / 新增依赖 / 真阻塞动作）在首轮合并呈现意图复述与最小计划，用户一次确认即同时生效。router 选中 approve 时也等放行。有效且已确认的 resume 不重复停。
- goal：意图与普通 PLAN 简要复述且不等用户；遇到大型项目 / 重大改动 / 架构调整时，首次方案落定或实质变更前仍先停等用户人话确认（仅本会话原话豁免时改为异源审），放行后后续切片与非重大 approve 由另一个模型审阅收敛，派不出时记录降级自审，不能宣称异源通过。
- 未命中停点的 reference 切换、片间检查点和就绪子任务之间，两种模式都仅在用户认知有增量时同步并继续且不等回复；复述不算用户确认。
- 两种模式都不会自动放行删除迁移数据、共享配置、线上 / 不可逆 / 对外发送、改 criterion、缺凭据等真阻塞。
- 子任务在父 ROADMAP 和子判据范围内不重复停意图或 approve；默认继承父 `confirm_mode`，也可在 ROADMAP 按子任务覆写为 `human`（HITL）或 `goal`（AFK），按各自模式完成首次 execute 前的 PLAN 确认，超范围才重入 intent / approve。

### 工程纪律要点

- **拆分**：优先按垂直切片（tracer bullet）切分端到端可验证路径，粒度以单个 fresh context window 可闭环为上限；选定 OpenSpec 后详细设计与切片清单归 `openspec/changes/`，`PLAN.md` 仅留 driver 指针。
- **设计**：先钉死模块接缝（seam）、深模块接口与测试面，仅三条件全满足时写极简 ADR（1–3 句），实时维护项目 `GLOSSARY.md`；高风险多解接口可选并行 Design It Twice。
- **排障与实施**：排障先建已实跑的 tight & red-capable 反馈回路并最小化（Minimise），列 3–5 排序假说，临时日志打 `[DEBUG-xxxx]` 前缀收尾全清；业务逻辑与 bug 修复默认在公开接缝走单测试垂直 TDD（Red → Green → Refactor，深化后替换旧浅层测试）。

## 9. 进度、知识与认知更正

每次动作后更新热状态和 INDEX，路由原因追加 history，决定写 decisions。`close` 写 SUMMARY：结果与验证、最终机制 / 根因、被推翻假设、关键决定、可复用经验、剩余风险和合入方式。

用户改目标或新证据推翻认知时：

1. 回 intent 按确认协议重新确认意图 / criterion，并使受影响的 PLAN 确认失效；用脚本修改非空 criterion 或重开任务时，旧确认自动回到 pending。
2. 旧认知标 `refuted` / `superseded`，保留当前结论与证据。
3. 只使受影响的计划、设计和未勾项失效，不重写无关历史。
4. 已归档 OpenSpec 历史不改；需要时新增修订子 change。

TASK 约 6 KB、`context/current.md` 约 8 KB 是压缩软预算；超出后下沉冷内容，保留判据、当前事实和证据指针。

## 10. 完成与旧任务恢复

`status: done` 必须同时满足：当前代码证据证明 criterion、用户限制与交付标准满足、评审处置完毕、所有直接子任务 done、父集成与总判据通过、SUMMARY 完整。子任务验证通过并提交到任务分支即可 done，由父任务集成；用户放弃的任务归档后保持 `archived`。根任务完成后发一次通知并同轮归档任务整树；不会自动 push 或合并。

旧任务里的 `phase/tier/status` 只作为历史元信息按现有产物兼容理解，不映射回固定双流程。伪造 `done` 缺 SUMMARY 或子任务未完成时，`reconcile --repair` 会修回 `active / close`；driver 已归档本身绝不会推出任务 done。

按需细则：

- 动态路由：`taskrail/references/router.md`
- 自动拆分：`taskrail/references/decompose.md`
- worktree：`taskflow/references/worktree.md`
- 确认停点：`taskrail/references/confirm-protocol.md`
- 完成清单：`taskrail/references/done.md`
- Web UI：`taskrail/references/ui-delivery.md`
- 多 worker：`taskflow/references/multi-worker.md`
