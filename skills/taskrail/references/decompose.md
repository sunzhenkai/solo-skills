# decompose：自动规划切片与子任务

## 目的
把总判据拆成可独立验证、可按依赖推进的交付结构，并自动建立和恢复子任务。

## 进入条件
多个可独立交付物、多项目、需要增量反馈、不同分支 / 交付节奏，或单次实施难以可靠回归。explore / design / execute 后发现这些信号也可重入。

## 跳过条件
一个连贯改动能在同一分支实施并验证；不要为了形式拆分。

## 所需输入
criterion、当前 plan、涉及仓库、已知契约与依赖。

## 执行方法
1. 先列交付边界和集成项，再判断不拆 / 切片 / 子任务。优先按**垂直切片（tracer bullet）**切分——每片或每个子任务贯通一条端到端可验证路径，避免按技术层水平硬切（先建全套表、再写全套 API、最后写 UI），粒度以单个 fresh context window 能独立闭环为上限。必须原子落地的是切片；能按契约独立交付的可作有依赖子任务。
2. **契约先打通与接口签名一致**：子任务之间有新增或变更的跨仓 / 跨服务契约时，首个就绪项是「契约打通」子任务：用一条最小样例让真实调用方与被调方跑通一次（实现可以写死返回，请求、序列化、鉴权与错误返回走真实路径），证据写 `evidence/`，按实测结果修订并冻结父 design 的契约（含函数/路由签名、字段名、类型、枚举值与错误码清单）。依赖该契约的子任务都依赖它，并逐一核对生产方与消费方引用完全一致。契约已在运行且本次不改时不加这一项。
3. 写 `ROADMAP.md`：项、类型、目标、子判据、涉及仓库、依赖、交付边界、可选确认模式（`human` HITL / `goal` AFK，留空继承父任务）。子判据合计覆盖总判据，依赖无环。若 `ROADMAP.md` 已在 `approve` 前定稿并随方案放行，本步保持原文件不重写，直接按其创建子任务以维持批准指纹一致。
4. 若拆成独立分支 / 发布 / 子任务或改变交付顺序，按 [confirm-protocol.md](confirm-protocol.md) 确认 ROADMAP（approve 已连同本 ROADMAP 放行且未变化时不重复停）；同任务内部切片不新增停点（重大整体方案仍以 `approve` 放行为前提）。所需确认未完成前不创建或激活子任务。
5. 所需确认完成后，对每个子任务自动创建轻量 pending TASK；使用：

   ```bash
   python3 <taskrail>/scripts/task_state.py init <workspace> <child-id> --title "<目标>" --criterion "<子判据>" --parent <parent-id> [--confirm-mode human|goal]
   ```

   已存在则核对是否同一项，不覆盖、不复制。子任务只拆一层，其内部再拆为切片。
6. 父任务成为协调容器：不直接写业务代码、不持实施 driver。共享契约与项目级硬约束由父任务维护源头，子任务仅引用本项适用约束；每子任务独立选 direct / OpenSpec，并可按 ROADMAP 覆写 `confirm_mode`（核心高危走 `human` HITL，边界清晰且接缝锁定走 `goal` AFK）。同仓子任务若依赖前序未合入子任务代码，通过 `prepare_worktree.py ... --base task/<parent>--<dep-child>` 串联基线。
7. 自动推进依赖已 done 的就绪项；将 pending 子任务置 active / plan，子任务推进期间父任务保持 `current_ref: decompose`。frontier 是 `active`、依赖全部 done 且 `claimed_by` 为空的子任务；正在做的优先，其次按 ROADMAP 顺序，用户点名则照办。
8. 多 worker 派发前，主会话先在锁内认领；成功才派发，已被他人认领则取下一 frontier 项：

   ```bash
   python3 <taskrail>/scripts/task_state.py claim <workspace> <parent-id>/subtasks/<child-id> --owner <worker-id>
   ```

   认领不替代同任务同仓写串行与 worktree 隔离。回收或重新派发用 `release`；stale claim 确认原 worker 已停止后才用 `release --force`。
9. 子任务 blocked 只停其依赖链。新增独立交付可追加 roadmap / pending TASK，但交付边界变化需重新确认；已完成项不改写，criterion 变化先回 intent。

## 产出
ROADMAP.md、`subtasks/<child>/TASK.md` 及热文档、父 TASK 的下一动作和路由记录。

## 完成门
所有项有子判据与交付边界，依赖无环，目录与 roadmap 一致，下一就绪项明确；涉及跨子任务接口时已核对签名/字段/类型/枚举与错误码一致，且子任务均已引用父任务适用的硬约束源头；没有可执行项且无阻塞时才回 plan 修正。

## 退出与重入
子任务的 `done` 指子判据已验证且改动已提交到任务分支，不要求已合入默认分支；合入由父任务集成后统一收口。父任务选就绪子任务；全部子任务 done 后父任务进 verify 做集成与总判据验证。若同一仓库存在多个已完成子任务分支，使用 `prepare_worktree.py <workspace> <parent>/integration <repo-id> <source-repo> --integrate task/<parent>--<c1> --integrate task/<parent>--<c2>` 在隔离集成 worktree 合并验证（冲突自动中止并回受影响子任务或 design），不碰源仓与默认分支。resume 先核对 roadmap 与部分创建的目录，再幂等补齐。

## ROADMAP 模板

```markdown
| 项 | 类型 | 目标 | 子判据 | 涉及仓库 | 依赖 | 交付边界 | 模式 |
|---|---|---|---|---|---|---|---|
| contract | 子任务 | 打通导出契约 | Web 经真实接口创建任务并下载一份写死内容的文件 | backend, web | 无 | 契约打通分支 | human |
| small-export | 子任务 | 小数据量导出可用 | 用户能导出并下载与查询结果一致的文件 | backend, web | contract | 独立分支 | goal |
| export-failure | 子任务 | 导出失败可见可重试 | 失败任务在页面显示原因，重试后可下载 | backend, web | contract | 独立分支 | goal |
| integration | 集成项 | 验证合并后的主流程 | 大数据量导出、失败与重试端到端通过 | backend, web | small-export, export-failure | 父任务验收 | 继承 |
```

每个子任务都贯通前后端、可单独验收；集成项由父任务执行，不另建子任务。
