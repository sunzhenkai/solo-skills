# taskrail 契约（workspace / 状态 / references / 父子任务）

task 系列唯一真源。其他细则与本文冲突时以本文为准；用户表达见 [user-report.md](user-report.md)，停点见 [confirm-protocol.md](confirm-protocol.md)。

**目录**：[1. 三根与正交维度](#1-三个根与三个正交维度) · [2. 主干与循环](#2-最小主干与动态循环) · [3. TASK 状态](#3-taskmd-状态) · [4. 目录结构](#4-任务目录) · [5. decompose 与原子性](#5-decompose-与交付原子性) · [6. 执行与 handoff](#6-执行与-handoff) · [7. 意图与认知变更](#7-意图与认知变更) · [8. 上下文与并发](#8-上下文与并发) · [9. 未决与待明确区](#9-未决问题与待明确区) · [10. 术语](#10-术语) · [11. Reference 统一契约](#11-reference-统一契约维护规范非运行时必读)

## 1. 三个根与三个正交维度

```text
<workspace>/
├── tasks/                  # 规划根：任务、父子任务、证据指针
├── openspec/               # 按需：所有 driver / changes
└── worktrees/<task-id>/<repo-id>/ # 代码根：各修改仓的 git worktree
```

- workspace 可以包含多个项目，也可以本身就是项目仓库；不要求 workspace 是 git 仓。
- 项目 checkout 可在 workspace 内外。每个任务在 TASK「涉及仓库」登记 repo_id、source_repo、worktree、branch、base。
- OpenSpec 命令 cwd 是 workspace；读改代码、测试、提交 cwd 是对应 worktree。项目自己的 `openspec/` 不自动写。
- 理解与设计（explore / diagnose / grill / design / approve）、交付结构（不拆 / 切片 / 子任务）、执行方式（direct / OpenSpec）分别判断。worktree、confirm_mode、worker 数量也不绑定这些选择。

## 2. 最小主干与动态循环

固定不变的是：目标与 criterion → 当前最小计划 → 动态 references → verify → close。中间不设固定顺序和 skip/full 档位。

新根任务从 intent 开始（兼容旧值 intake），`context/current.md` 的意图确认状态属于热状态；criterion 已填写不代表确认完成。意图与 PLAN 的确认属于对应 reference 的完成门，不新增固定阶段；未命中停点的进度同步按用户认知增量触发，不改变路由，也不要求用户回复。

每轮按 [router.md](router.md) 重新判断 enter / continue / skip / reopen。reference 依赖产物和证据，不依赖“上一阶段”（维护规范见文末「Reference 统一契约」）。相同输入下不得无理由重复进入同一环节；没有新证据时必须改变动作或报告真阻塞。

## 3. TASK.md 状态

```yaml
slug: <kebab-case>
parent: null | <parent-task-id>
status: pending | active | blocked | done | archived
claimed_by: null | "<worker-id>"  # 仅子任务
claimed_at: null | "<ISO 8601 timestamp>"  # 仅子任务
current_ref: intent | plan | explore | diagnose | grill | design | approve | decompose | execute | review | verify | close | null
confirm_mode: human | goal
execution: direct | openspec | null
criterion: "<一条可检查的话>"
driver: null | "<task-id>-driver"
created: YYYY-MM-DD
updated: YYYY-MM-DD
# 旧字段与 intake / gate_bypass 等按需兼容保留；archived / reopened 在动作发生时写
```

- `pending`：子任务已规划但未就绪；`active`：可推进；`blocked`：只表示需要外部输入或环境解锁。
- `claimed_by / claimed_at` 仅子任务持有，旧任务缺字段视为未认领。frontier 是 `active`、ROADMAP 依赖全部 done 且 `claimed_by` 为空的子任务；decompose 负责依赖激活，脚本不解析 ROADMAP。
- 主会话在派发前用 `task_state.py claim` 锁内认领，同一 owner 重入幂等；回收用 `release`，确认原 worker 已停止后才用 `release --force`。`reconcile` 报告并保留认领，不按时间自动清理。
- `current_ref` 只是当前动作，不是完成百分比。direct 任务的实施进度看 PLAN checkbox；OpenSpec 任务看 change checkbox；父子结构看 ROADMAP 与子 TASK。
- `execution` 和 `driver` 不决定任务生命周期。driver 归档后若未验收，`current_ref: close` 或 `verify`，绝不能直接推导 done。
- `status: done` 必须同时满足：[done.md](done.md) 全过、SUMMARY.md「结果与验证」含具体验证方式与实测通过结果、未决 `U-n` 清零、`reviews/*.md`「处置记录」表无未闭合 Blocker / Major `RF-n`、所有直接子任务 done；`task_state.py` 机械检查上述 done 条件，以及切到 `plan` / `execute` 时的意图确认，切到 `execute` 时的 active 状态、非空 criterion、PLAN.md「开工前提」与实施确认、未决 `U-n` 和批准文件（`reviews/APPROVED.md` 须带与当前方案输入一致的 `- 批准指纹：sha256:...`，缺指纹报 `approval-unstamped` 并可用 `approval-digest --stamp` 补印；存在 `design/*.md`、出错后果为高或已有批准文件时不可用 `not-required` 跳过；子任务另查父任务批准及父 `ROADMAP.md` 子判据覆盖）。human 只认 confirmed，goal 与继承父意图的子任务可记 not-required；门禁只在切换时检查，已在 execute 的旧任务不因缺少新增 PLAN 字段或存量缺指纹而被阻断恢复（缺指纹记告警），但若 `reconcile` 检测到已知失效（`APPROVED.md` 驳回 / `stale` / 指纹失配，或 `PLAN.md` 实施确认回 `pending`），判为错误并回路由至 `approve` / `plan`。
- 子任务 `done` 指子判据已验证且改动已提交到任务分支，不要求已合入默认分支。
- 非空 criterion 被修改或任务重开时，脚本把旧意图、PLAN 确认重置为 pending、已有批准文件标为 `stale`，并在输出的 `confirmations_reset` 列出被改文件；若已存在 `SUMMARY.md`，在 `TASK.md` 记 `invalidated_verify_sha256` 要求补充新轮次验证（且禁止同次置 `done` 或维持 `execute` / `verify` / `close`）。
- 状态写入与 INDEX 重建使用 `scripts/task_state.py`；INDEX 是派生物，不是第二状态源。

## 4. 任务目录

```text
tasks/
├── INDEX.md
├── ongoing/<parent>/
│   ├── TASK.md               # 热状态：目标、判据、当前/下一动作、repo 与产物指针
│   ├── PLAN.md               # 当前计划；容器型父任务只写协调与集成
│   ├── ROADMAP.md            # 仅拆分：切片 / 子任务 / 集成项与依赖
│   ├── context/current.md    # 当前有效事实与假设
│   ├── context/sources.md    # 证据索引
│   ├── design/               # 按需：grill、design、契约、ADR
│   ├── reviews/              # 按需：approve / review
│   ├── evidence/             # 按需：复现、测试、集成、性能证据或指针
│   ├── decisions.md          # 决定与 superseded 关系
│   ├── history.md            # 冷历史：路由、更正、状态迁移
│   ├── SUMMARY.md            # close 产出
│   └── subtasks/<child>/     # 结构同父任务；只拆一层
└── archive/<yyyy-mm-dd>/<parent>/
```

子任务内部再拆只能是切片。`init` 仅懒创建热三件（`TASK.md`、`PLAN.md`、`context/current.md`），`decisions.md` 与 `history.md` 首次写入时再建。父任务若有子任务则不直接写业务代码、不持实施 driver，只维护共享契约、依赖和集成验收；每个子任务独立选择 direct 或 OpenSpec，且默认继承父 `confirm_mode`、可按 ROADMAP 覆写为 `human`（HITL）或 `goal`（AFK）。

## 5. decompose 与交付原子性

[decompose.md](decompose.md) 在多个交付边界、多项目、增量反馈或单次难以回归时自动进入，可在 explore / design / execute 后重入。

- **切片**：必须同一交付一起落地，共享任务分支，后片依赖前片未发布代码；一个任务 driver 下的子 changes。
- **子任务**：可独立实施和验证，通过明确契约集成，可有独立分支与交付节奏；位于父任务 `subtasks/`。
- 是否有“代码依赖”不是唯一判据；必须原子落地的是切片，能按契约独立交付的可作有依赖子任务。
- decompose 一次创建所有子任务的轻量 pending TASK，细节按就绪顺序展开。一个子任务 blocked 只停其依赖链。
- 全部子任务 done 后父任务进入 verify，执行集成项和总判据；同仓多子任务通过 `prepare_worktree.py ... <parent>/integration --integrate` 在隔离集成 worktree 合并验证，不能按子任务数量直接 done。

## 6. 执行与 handoff

所有 git 代码任务默认调用 `<taskflow>/scripts/prepare_worktree.py`，direct 与 OpenSpec 共用 [../taskflow/references/worktree.md](../../taskflow/references/worktree.md)。

OpenSpec 只在用户要求、长期 spec、多会话 / 多 worker 编排或正式 change 产物有需要时使用；选定后详细设计与切片清单归 `openspec/changes/`，`PLAN.md` 仅留指向 driver 的指针。只有 OpenSpec 路径走 [handoff.md](handoff.md) 与 `check_handoff.py`；仅无 `design/*.md`（`grill.md` 除外）、出错后果为低且无已有批准文件的任务可按 router 跳过 approve，此时交接节记录 `批准：not-required: <理由>`。`openspec/changes/` 位于任务目录外、不随外部快照导出，不纳入批准指纹，实施超出批准范围须回 `approve`。direct 路径不建 driver、不跑 handoff 门。

## 7. 意图与认知变更

用户改目标 / criterion，或新事实推翻输入时：

1. 回 [intent.md](intent.md) 纠偏；criterion 变化按确认协议放行。
2. 在 `context/current.md` 把旧认知标为 `refuted` / `superseded`，写当前结论和证据。
3. `history.md` 追加更正原因，`decisions.md` 用 superseded 关联旧决定。
4. 只使受影响的 plan / design / checkbox 失效并重入对应 reference；已完成且不受影响的历史不改写。
5. 已执行的 OpenSpec 任务只增删改未勾项，必要时建修订子 change；已归档历史不改。

## 8. 上下文与并发

默认只读 TASK、当前计划或 ROADMAP 就绪行、context/current、当前 reference 及其所需产物。history、全部子任务设计、全部 changes 和原始日志不默认加载。

TASK 约 6 KB、context/current 约 8 KB 是压缩软预算；超出时把冷历史与原文下沉，保留判据和证据指针。父会话不加载所有子任务上下文，worker 只收本人范围、判据、契约、worktree 和证据要求。

只读 explore / review、不同子任务或不同仓库可并行；同任务同仓写操作串行。worker 不直接改父 TASK；父编排者统一更新协调状态。详见 [../taskflow/references/multi-worker.md](../../taskflow/references/multi-worker.md)。

## 9. 未决问题与待明确区

`context/current.md` 按需维护「未决问题」和「待明确区」，旧任务没有这两节时视为空，首次出现相应未知时再补。

- **未决问题 `U-n`**：能准确写出问句和解决形式的问题；记录问题、解决形式和依赖。判断依据是能否准确提问，不是能否立即回答。
- **待明确区 `F-n`**：只能描述模糊区域、尚不能准确提问的未知；记录区域和重估触发，不预拆成未来步骤。
- 每个路由轮次最多解决一个依赖就绪的 `U-n`，router 按问题证据选择现有 reference，不新增 `current_ref`；goal 可在后续轮次继续，不增加逐票停点。
- 解决 `U-n` 后，事实写当前事实，决定写 `decisions.md`，长证据写 `evidence/` 或 `design/`，并把该项移出未决表。新证据使 `F-n` 能准确提问时，毕业为新的 `U-n` 并移出待明确区。
- `U-n` 因新证据失效时把原因写 `history.md`；影响已有决定时按 `superseded` 关联，已完成且不受影响的历史不改写。
- PLAN 只展开当前就绪动作与重估触发；ROADMAP 只写交付结构。`design/<topic>.md` 的未决节只列 `U-n / F-n` 与指针，详情只在 `context/current.md` 维护。

## 10. 术语

| 术语 | 含义 |
|---|---|
| reference | 有进入 / 跳过 / 输入 / 产出 / 完成门 / 重入规则的可组合环节 |
| workspace | 任务与 OpenSpec 的统一规划根 |
| worktree | 某修改仓属于某任务的 git worktree，不是普通目录副本 |
| criterion | 判断任务是否完成的一条可检查原文 |
| 未决问题 | 可准确提问并写明解决形式的 `U-n`，存于 context/current |
| 待明确区 | 尚不能准确提问、只记录区域与重估触发的 `F-n` |
| ROADMAP | 父子结构、依赖、涉及仓库和集成项唯一真源 |
| 切片 | 同一任务、同一交付分支内按依赖滚动的 change |
| 子任务 | 父任务下可独立实施验证、按契约集成的任务 |
| handoff | direct/OpenSpec 选择后，仅 OpenSpec 进入 driver 前的载荷核对动作 |
| 热状态 | resume 默认读取的最小 TASK / 当前事实 / 当前计划 |

## 11. Reference 统一契约（维护规范，非运行时必读）

每个路由型 reference 按统一八节编写：`目的` / `进入条件` / `跳过条件` / `所需输入` / `执行方法` / `产出` / `完成门` / `退出与重入`。

- 进入条件写可观察信号，跳过条件写已有证据，不用“复杂 / 简单”代替；所需输入是文件、判据或事实，不是“先走某阶段”。
- 完成门必须可由文件、命令、测试或评审结论检查；重入只修订受影响产物，无新证据不重复完整动作。
- reference 只声明自身动作，路由统一归 [router.md](router.md)，状态与目录统一归本文件；UI、质量、多 worker 等支撑策略按需在环节内加载，不另占 `current_ref`。
