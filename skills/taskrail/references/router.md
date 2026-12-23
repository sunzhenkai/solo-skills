# 动态路由

每次进入、继续、跳过或重入前读。状态枚举与父子任务规则见 [contract.md](contract.md)。

## 路由算法

1. 检查 `context/current.md` 的意图确认状态：缺失、pending 或 assumed 时回 [intent.md](intent.md)，human 由用户确认为 confirmed，goal 简要复述后记 not-required；子任务继承的 not-required 可直接通过。criterion 为空或不可检查，回 [intent.md](intent.md)；criterion 已填写不等于意图已确认。
2. 代码任务没有当前最小计划，进 [plan.md](plan.md)。当前 reference 的输入与完成门仍成立才 continue；产物已满足且没有失效信号就 skip / exit。
3. 从 `context/current.md` 选一个依赖就绪、最能解决当前最关键不确定性的 `U-n`，按下表选择对应 reference；一次只选一个。没有 `U-n` 时按当前事实选择。
4. 代码实施统一进 taskflow execute；PLAN 未满足完成门（含「开工前提」与当前模式所需的实施确认）不得进入。实施后有证据才进 verify，最终 close。
5. 把 enter / skip / exit / reopen 与一句理由追加到 history.md；不维护第二份完成百分比。

## 信号与选择

| 当前事实 | 选择 | 可跳过的证据 |
|---|---|---|
| 改点、依赖、约束或影响面未知 | explore | 当前 commit 下已有相关入口与约束证据 |
| 阻碍当前路径的 `F-n` 尚不能准确提问 | explore 做一次最小探索，形成 `U-n` | 已有证据能准确提问，或不妨碍当前交付 |
| bug / 性能 / flaky 原因未证明 | diagnose | 原因已有一手证据，或只是明确文案 / 配置错误 |
| 多个方案带来实质外部取舍，约束冲突 | grill | 没有会改变方案的关键未知或取舍 |
| 大型项目、公共 / 内部契约、数据、架构、迁移变化 | design | 完全沿用现有模式且无结构 / 架构 / 契约变化 |
| 命中 [approve.md](approve.md) 条件（大型 / 重大 / 架构 / 公共契约变更、落 `design/*.md`、用户要求审批、难逆高风险、PLAN「出错后果」为高或改判据） | approve | 小范围沿用既有架构、未建 `design/*.md`（`grill.md` 除外）、出错后果为低的可逆改动且用户未要求审批（停点与豁免见 [confirm-protocol.md](confirm-protocol.md)） |
| 多交付、多项目、需要增量反馈或一次难回归 | decompose | 一个连贯改动即可实施并验证 |
| 用户 / 方案明确要求独立评审，或命中观感交付验收 | review | 默认跳过；常规代码改动由 execute 的提交前 diff 自检与 verify 闭环，不自动触发 code review 或 `way2cr` |
| 全部实现产物就绪 | verify | 无；代码任务不得跳过验证 |
| 验证全过 | close | 无；done 与归档必须经过 close |

任务类型只是信号，不是固定路线：跨模块不必然 OpenSpec；改动小但原因未知仍需 diagnose；纯机械批量改动可 decompose 而不另起复杂设计，但涉及重大 / 架构 / 契约调整须按 [approve.md](approve.md) 走 design 与 approve。

## 执行中重新路由

- 找不到入口或事实冲突 → explore；任一关键前提被推翻且动摇已确认方案或契约时停 execute 回 design / plan 重新路由。
- 下游失效范围：`criterion` 变更 → intent / PLAN / APPROVED / 旧 SUMMARY 失效；`design` 契约变更 → APPROVED / 受影响 PLAN；`PLAN` 范围或步骤实质变更 → PLAN 实施确认回 pending。
- 测试 / 修复失败且原因未知 → diagnose；原因明确 → execute。
- 新出现重要方案取舍 → grill；新发现契约 / 数据 / 迁移问题 → design，必要时 approve。
- 新出现独立交付或集成边界 → decompose；只追加未完成的 roadmap 项。
- reviewer Blocker / Major 指向实现 → execute；指向方案 → design / grill。
- 子任务完成 → 父任务选下一就绪项；全部完成 → 父任务 verify。
- criterion 改变 → intent；只使受影响产物失效。
- 多种合理交付物或关键意图假设把握低 → intent 做最小区分探索；新证据推翻当前理解 → intent，即使 criterion 原文未变；只使受影响产物失效。
- 工具 / 传输故障按退避重试，不伪装成代码根因；缺权限 / 凭据才 blocked，其他就绪项继续。

## 防振荡与上下文

同一 reference 在输入和证据没有变化时不得重跑完整动作；连续两次没有新证据就不能继续盲试，应换动作（explore ↔ diagnose、grill）或按真阻塞停。resume 先 reconcile，不机械沿用旧 current_ref。

每次只加载选中的 reference 及其必需产物。父任务只读 ROADMAP、共享契约和就绪子 TASK；不把兄弟子任务、历史和原始日志带入。
