# plan：当前最小计划与验证策略

## 目的
把 criterion 变成当前可执行的一小组动作，不预设后续所有细节。

## 进入条件
目标与 criterion 已明确，但 PLAN.md 缺失、已失效或下一动作不可执行；或即将 execute 而当前实施内容尚未完成所需确认。

## 跳过条件
PLAN 与当前事实一致，下一步和验证方式明确；若下一步是 execute，当前模式所需的实施确认已完成且覆盖当前实施内容。

## 所需输入
TASK 目标 / criterion、用户限制、context/current 和已有相关产物。

## 执行方法
1. 先填 PLAN「开工前提」再定步骤，把返工挡在写代码之前；小任务每项一行即可，缺项或占位时 `task_state.py` 拒绝进入 execute：
   - **验收对照**：把 criterion 和用户限制拆成逐条要求，每条对应步骤与验证；没有对应步骤的要求就是漏项。
   - **关键前提**：列出错了就要改方案的事实，如接口字段与枚举值、第三方库行为、线上数据现状、调用方与执行顺序，每条写实测出处（任务基线上的 `文件:行`、命令输出或真实响应）。拿不出出处的先做最小实验，按结果定步骤；确实没有就写「无」和理由。
   - **基线**：写 `<repo>@<commit>` 与落后远端的提交数。先 `git fetch` 源仓（只更新远端引用），再按 [worktree.md](../../taskflow/references/worktree.md) 的默认基线核对；源仓 checkout 与基线不同就按基线重看改点。非代码任务写「不适用」。
   - **出错后果**：以「低」或「高」开头，写最坏影响谁、怎样止损。涉及资金 / 计费、批量写入、流量放大、权限安全的记「高」：转 [approve.md](approve.md)，方案按 [design.md](design.md) 写明放大诱因与代码级硬上限。
   - **带入未决**：仍在未决表的 `U-n` 逐个写为何不阻塞本次实施；写不出就先解决，没有写「无」。
2. 写当前最少的动作与对应验证；PLAN 只展开依赖就绪的 `U-n`，`F-n` 仅保留重估触发，毕业后再按当时证据细化。
3. direct 任务用 PLAN checkbox 跟踪实施；选定 `execution: openspec` 后，详细设计与切片清单归 OpenSpec changes，`PLAN.md` 仅保留指向 driver 的一行指针、验证、开工前提与实施确认，不两头重复维护。
4. 只读 explore / diagnose 可沿当前最小计划继续。存在 `design/` 或命中重大方案时，先按 `anti-lazy` 核对决策边界与目标差距，并按 [approve.md](approve.md) / [confirm-protocol.md](confirm-protocol.md) 落 `reviews/APPROVED.md`。首次 execute 前或实施方案实质变化后，按确认协议完成实施确认（human 展示范围、步骤、验证与回退等明确确认，goal 复述增量继续）。
5. 把确认状态、依据和覆盖范围写进 PLAN「实施确认」：human 以用户明确确认记 confirmed（低风险任务已在首轮合并确认意图与最小计划时，同轮记 confirmed 并写明合并确认依据），goal 以简要复述已给出记 not-required。实施范围、步骤或验证策略实质变化后回 pending；实施中新增仓库 / 依赖、公共契约 / schema / 迁移 / 共享配置，或需要使用未提交改动，也回 pending 并重新确认。只更新 checkbox 或证据不改变状态。
6. 每个实际执行的子任务首次 execute 前按自身 `confirm_mode`（默认继承父任务，可在 ROADMAP 覆写为 `human` HITL 或 `goal` AFK）确认自己的当前 PLAN；继承父意图或范围内 approve 不代替这一步。
7. 涉及写删迁、共享配置或难逆动作，写备份 / 回滚并按确认协议停。
8. 出现交付边界时转 decompose，不在 PLAN 再抄一份父子状态。

## 产出
`PLAN.md`：开工前提、当前步骤、验证策略、必要约束、产物指针和实施确认记录。

## 完成门
「开工前提」每项有实质内容，每个当前步骤可执行、可验证，最后能走到 criterion；没有隐含扩大范围。存在 `design/` 产物时须已有 `reviews/APPROVED.md`（或父批准覆盖）；进入 execute 前，human 的当前实施内容必须为 confirmed，goal 已完成所需重大方案放行并简要复述；确认前不得进入 execute 或写代码。

## 退出与重入
按 router 选下一 reference。新事实使步骤失效时只改未执行部分，已勾项保留证据；实施内容实质变化时重入本环节并重新确认。
