# verify：判据、回归与集成验证

## 目的
用当前代码和可复验证据证明交付成立，而不是用计划、checkbox 或归档状态代替。

## 进入条件
当前实施项已完成，或父任务的直接子任务全部 done。代码任务不得跳过。

## 跳过条件
仅纯问答且无交付物；其他情况无跳过。

## 所需输入
criterion、PLAN / driver 验证记录、交付标准、当前 worktree、子任务 SUMMARY（若为父任务）。

## 执行方法
1. 先核对基线：重跑 `prepare_worktree.py ... --fetch --json`，`remote_behind` 大于 0 时查远端新提交是否碰到同一文件、契约，或迁移编号、端口、枚举值等易撞资源；有交集就在任务分支合入最新基线再验证，没有就记下落后数。无远端时跳过。
2. 在对应 worktree 跑 focused tests，再跑受影响的静态检查与回归（涉及共享状态或并发路径时对受影响包加跑竞态检测如 `go test -race`，核心链路优先调用真实本地引擎而非手工拼装 mock）；命令和结果写证据文件，摘要有路径。需要确定性落盘与代码指纹校核时，可选运行 `python3 <taskrail>/scripts/record_evidence.py run <task-dir> --name <id> --cwd <worktree> -- <cmd...>` 并在收口前用 `record_evidence.py check <task-dir> --worktree <worktree>` 校验新鲜度（无本地 worktree 且未提供预期指纹时显式报 `freshness: unverified`）。
3. 按 PLAN「验收对照」逐条核对 criterion、用户“不做”和交付标准，并按 `anti-lazy` 过交付闸门（逐条对账无静默漏项、按原始场景实跑验证而非静态替代、核对 diff 与同类点无半成品、阻塞缺口必补齐）；代码变化后旧证据失效。
4. 父任务必须执行 ROADMAP 集成项和跨仓主流程，再验总判据；不能只汇总子任务结论。
5. reviewer Blocker / Major 修复后重验；需要接受未修复项时，human 按确认协议由用户明确接受并记录 accepted-recorded，goal 不放行，执行者不能自行接受。缺证据不能标通过；验证不足或缩小交付按确认协议重新放行。
6. Web UI 与其他交付类别按命中的质量包补证据；「出错后果」为高的，实跑一次硬上限与止损办法并留证据。

## 产出
当前任务的验证记录与证据指针；direct 写 PLAN / evidence，OpenSpec 写 driver proposal 验证记录。

## 完成门
[done.md](done.md) 除 SUMMARY / 归档动作外全部满足；任何未验证项按实际缩小交付处理，不能静默通过。

## 退出与重入
全过进 close；实现问题回 execute，原因不明回 diagnose，方案问题回 design / grill。

## 常见逃逸借口与正确做法

| 逃逸借口 | 正确做法 |
|---|---|
| 「所有子任务都 done 了，父任务可以直接标 done」 | 父任务进入 verify 跑 ROADMAP 集成项与总判据，同仓多子任务走 `--integrate` 隔离合并验证 |
| 「改动在 git 分支里可逆，跳过 approve 也没事」 | 命中 `design/*.md`、`出错后果：高` 或重大改动，先走 approve 落 `reviews/APPROVED.md` 并补印指纹 |
| 「先把出错后果写成低，省去写 APPROVED.md」 | 涉及资金/计费、批量写入、流量放大或权限安全按实记「高」，补硬上限与止损预案并走 approve |
| 「已经读过完整 diff，免跑原始场景测试」 | 在当前 worktree 实跑原始场景与 focused tests，换代码后重跑使新证据覆盖最新内容 |
| 「代码已按评审修完，先标 done 再等复审」 | 未复核的 Blocker/Major 保持 `fixed-pending-recheck` 并留在未完成态，复核实跑通过后再改 `fixed` |
| 「SUMMARY 写一句已完成 / 测试全过就行」 | 在「结果与验证」写出具体验证动作、命令或证据路径及明确通过结果 |
