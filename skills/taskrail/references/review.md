# review：按需独立评审

## 目的
仅在用户或方案明确要求独立评审，或命中观感交付验收时引入独立只读评审，暴露实现者盲区。

## 进入条件
用户明确要求独立评审、已确认方案（PLAN / design / approve）写明评审项，或任务命中观感交付验收（见 [done.md](done.md)「观感验收」）。

## 跳过条件
默认跳过。未显式要求独立评审且非观感交付的常规代码任务（含跨模块、公共契约或较大 diff），由 execute 阶段的提交前 diff 自检（[execution-discipline.md](../../taskflow/references/execution-discipline.md)）与 verify 验证直接闭环，不自动进入本环节。

## 所需输入
criterion、当前提交号或 worktree diff、审与不审范围、相关 design / 契约与运行态证据（截图 / 测试输出）。

## 执行方法
1. 调用 `role-review`（`mode=review` + 完整 `roles=` 与审阅边界）；需跨机器 / 跨模型 Endpoint 派发时带 `endpoint=` 经 `agent-roster` 执行。对应下游 skill 未安装或不可用时，按 [confirm-protocol.md](confirm-protocol.md)「异源模型审」派异源模型或显式记录降级自审，不静默宣称独立通过。纯 Git diff / MR / PR 自动化代码审查不纳入本环节，如需可提示用户另行调用 `way2cr`。
2. 评审报告落 `reviews/<topic>.md`；Blocker / Major 按稳定编号 `RF-n` 跟踪，并在本文件（或汇总 `reviews/findings.md`）维护唯一 `## 处置记录` 表格（`| ID | 级别 | 摘要 | 状态 | 依据 |`，模板见 [templates.md](templates.md)），供 `task_state.py` 在置 `done` 时按列校核。
3. 处置记录由本任务维护：`fixed` 需在「依据」列附修复后重验证据；外部或异源评审检出的 Blocker / Major，作者同会话修订后在经原评审方复核或实跑重验通过前须记为 `fixed-pending-recheck`（显式注明待复审，脚本阻断 `done`），不得由作者单方面宣称已彻底闭合；`accepted-recorded` 在 human 需用户明确接受并在「依据」列留痕（含用户明确跳过复审定稿时在批准记录留痕），goal 不放行 Blocker / Major。`goal` 模式下，P2 / P3 低优或建议类 findings 由编排者（Leader）结合 `criterion`、影响面与变更成本直接裁决修复或跳过，并把裁决理由记入 `reviews/<topic>.md` 与 `decisions.md`，不逐条打断用户。

## 产出
`reviews/<topic>.md` 评审报告与 findings 处置记录。

## 完成门
所有 Blocker / Major 已 `fixed` 并重验，或按确认协议记为 `accepted-recorded`。

## 退出与重入
全部处置通过转 verify；指向实现回 execute，指向方案回 design / grill。代码变化后受影响的 findings 作废重审。
