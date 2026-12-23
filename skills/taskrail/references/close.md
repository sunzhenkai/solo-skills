# close：总结知识并完成归档

## 目的
把验证过的交付变成可恢复结果和可复用知识，再安全关闭任务。

## 进入条件
verify 全过；或用户明确放弃 / 关闭未完成任务（此时 status 为 archived，不是 done）。

## 跳过条件
无。driver 已归档、criterion checkbox 已勾都不能替代本环节。

## 所需输入
criterion、验证证据、decisions、context/current、ROADMAP / 子任务状态。

## 执行方法
1. 写 `SUMMARY.md`：「结果与验证」须至少包含一条具体验证方式与实测通过结果（未运行、失败或空话由脚本拦截）；另写最终有效机制 / 根因、被推翻假设、关键决定、可复用经验、剩余风险、后续项和长期文档链接；未阻塞交付的 `F-n` 写入剩余风险或后续项，从 `context/current.md` 移出的非阻塞 `U-n` 一并保留原编号、非阻塞依据与后续落点。单一明确小改可用 3 段紧凑版（结果与验证、分支与合入方式、剩余风险），不硬凑空节。
2. 只有跨任务仍成立的知识才提升到 AGENTS / ADR / glossary / 项目 wiki；任务特例留在 SUMMARY，不自动改 Skill。落点按内容分：
   - 触及架构边界、锁死选型或反直觉取舍（难逆转、无上下文反直觉、存在真实权衡）的决定，按 [done.md](done.md) 从 `decisions.md` 提升为仓库内 `docs/adr/NNNN-*.md` 随代码提交（简洁记录动机、已落地选择与验证落点、备选及后果，可复用 `domain-modeling` 精简格式）。
   - 项目有 Atlas 时运行其 `status`，`stale_pages` 非空就把复核交给 `project-atlas`，或在 SUMMARY 后续项列出过期页。
   - 可复用经验、踩坑和操作台账写入既有知识库（无则留在 SUMMARY），保留来源、置信度与时效。
   - 跨项目验证的通用方案模式可交 `project-patterns` 沉淀为模式卡（未安装则留在 SUMMARY）。
   - 跨任务的 skill 改进交给 `skill-upgrader`，单次经验只留在 SUMMARY。
3. 完成通知按 [user-report.md](user-report.md) 突出交付结果、验证结论与落地方式；若改动仍在 worktree 或非默认分支、尚未推送或未合入默认分支，完成通知必须明说分支名与未合入状态，并主动提示转入 `session-wrap` 处理推送、提 MR/PR 与清理 worktree（绕过明显弯路或需复盘提效时可另走 `way2better` 或工作区知识/记忆收尾流程），需要 diff / MR 级代码审查时可另行运行 `way2cr`（本环节不 push、不自动清理 worktree、不自动调用 `way2cr`）。
4. 按分支交付态分流收口：
   - **子任务**：子判据已验证、改动已提交到任务分支且 SUMMARY 写明分支与未合入状态，即可 `--status done --current-ref close`；不单独合入、归档或移交 `session-wrap`，由父任务按 [decompose.md](decompose.md) 集成。以下两条只用于根任务。
   - **已合入默认分支、已提 MR/PR，或无待合入代码分支**：按 [done.md](done.md) 最终核对，执行 `task_state.py update ... --status done --current-ref close`（检查 SUMMARY 和所有直接子任务 done），并按「归档与重开」同轮归档整棵任务树并重建 INDEX。
   - **改动仍在本地任务分支且尚未推送或合入**：写完 `SUMMARY.md` 并保持 `status: active`、`current_ref: close`，移交 `session-wrap` 决定合入或提 MR；合入/提 MR 完成后再由 `session-wrap` 触发最终 `done` 与归档（若用户选仅推送暂不合入，则维持 `active` 记待合入断点）。
5. 未完成关闭不伪写成功总结。

## 产出
SUMMARY.md、长期知识指针（按需）、done 状态和可读的完成通知。

## 完成门
SUMMARY 存在、判据证据有效、子任务全 done、状态与 INDEX 一致，归档路径可读。

## 退出与重入
任务结束。reopen 后 status 回 active，重新确认意图后从受影响 reference 重入；旧 SUMMARY 不覆盖，追加新验证和更正。

## 归档与重开

原则：不覆盖、保留未结项、整树移动、INDEX 可重建。

- **完成归档**：满足上述归档条件（close 完成、status done 且代码已合入/已提 MR 或无待合入分支）后同轮把父任务整树移到 `tasks/archive/<yyyy-mm-dd>/<task-id>`（经 `task_state.py archive <workspace> <task-id>`，子任务留在 subtasks）；搬前核对未结子任务、未决、driver / worktree 现状与目标路径冲突（冲突则停）；脚本原子写入 `archived` 日期、移动整树并重建 INDEX，随后核对新路径可读、旧路径不存在并清绑定。driver 已在 workspace openspec 中归档不等于任务可归档。
- **未完成关闭**：仅用户明确放弃 / 关闭时先用 `task_state.py update ... --status archived` 再跑 `archive`；脚本保留 archived，不要求 SUMMARY 与子任务完成，不伪写成 done 或成功 SUMMARY。
- **reopen**：仅用户明确要求时执行。先报告归档任务、driver 与 worktree 现状（目标 ongoing 路径冲突则停），用 `task_state.py reopen` 将整树搬回 ongoing，status 回 active、current_ref 回 intent，旧意图与 PLAN 确认重置为 pending、旧批准标 `stale`，并在 `TASK.md` 记 `invalidated_verify_sha256`（要求保留旧 SUMMARY 并追加新轮次验证），记 reopened 日期与原因，保留旧 SUMMARY / history / decisions，重建 INDEX 后重新确认意图与「开工前提」，再按 `reconcile` 与 router 从受影响 reference 继续；旧 driver 不自动删除或复用。
