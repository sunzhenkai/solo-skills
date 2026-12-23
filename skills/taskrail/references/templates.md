# 落盘模板

新建与状态更新优先使用 `scripts/task_state.py`，不要手工复制整套文件。字段以 [contract.md](contract.md) 为准。

**目录**：[TASK.md](#taskmd热状态) · [PLAN.md](#planmd) · [ROADMAP.md](#roadmapmd) · [context/current.md](#contextcurrentmd) · [decisions / history](#decisionsmd--historymd) · [SUMMARY.md](#summarymd) · [design](#designtopicmd) · [reviews 处置表](#reviewstopicmd处置记录表) · [APPROVED.md](#reviewsapprovedmd)

以下是意图已确认后的 TASK 示例；新建根任务由脚本写 `current_ref: intent`（兼容旧值 `intake`），确认后才进入 plan。

## TASK.md（热状态）

```markdown
---
slug: <task-id>
parent: null
status: active
current_ref: plan
confirm_mode: human
execution: null
criterion: "<完成判据>"
driver: null
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
# <标题>

## 目标
<一句话>

## 完成判据
<criterion 原文>

## 下一动作
<当前可执行动作>

## 涉及仓库
| repo_id | source_repo | worktree | branch | base |
|---|---|---|---|---|

## 产物指针
- PLAN.md
- context/current.md
```

子任务另有 `claimed_by: null` 和 `claimed_at: null`，由 `task_state.py claim / release` 更新；旧任务缺字段视为未认领。

TASK 只保留恢复所需热信息；路由历史、长决定、原始证据分别放 history.md、decisions.md、evidence/。约 6 KB 后压缩下沉，不截断 criterion。

## PLAN.md

```markdown
# 当前计划

## 开工前提
- 验收对照：<criterion 每条要求 → 步骤与验证>
- 关键前提：<错了就要改方案的事实 → 实测出处；没有写「无」和理由>
- 基线：<repo@commit，落后远端 N 个提交；非代码任务写「不适用」>
- 出错后果：<以「低」或「高」开头：最坏影响与止损办法>
- 带入未决：<U-n：为何不阻塞；没有写「无」>

## 当前步骤
- [ ] <动作> — 验证：<命令或检查>

## 验证策略
<focused tests、回归、集成与证据落点；非小改按真实故障面补 Review Focus → 定向测试>

## 约束 / 回滚
<按需：项目级硬约束（父任务维护源头、子任务只记本项适用指针）与回滚办法>

## 实施确认
- 状态：pending | confirmed | not-required
- 依据：<human 写用户明确确认原话与日期；goal 写简要复述已给出>
- 范围：<覆盖的当前实施步骤与验证策略>
```

「开工前提」写法见 [plan.md](plan.md)。human 进入 execute 前必须为 confirmed，goal 记 not-required。实施范围、步骤或验证策略实质变化后回 pending（非空 criterion 被修改或任务重开时由脚本重置）；只更新 checkbox 或证据不改变状态。direct 的 PLAN checkbox 是实施进度；OpenSpec 实施进度只在 change checkbox。父子结构只写 ROADMAP，不在这里复制状态。

## ROADMAP.md

见 [decompose.md](decompose.md)。只在拆分时存在；集成项由父任务验收。

## context/current.md

```markdown
# 当前事实与假设

## 意图
- 确认状态：pending | confirmed | not-required

## 未决问题
| ID | 问题 | 解决形式 | 依赖 |
|---|---|---|---|
| U-n | <能准确写出的问句> | <有出处的事实 / D-n 决定 / 方案> | <U-n 或证据条件；无则写无> |

## 待明确区
| ID | 模糊区域 | 重估触发 |
|---|---|---|
| F-n | <尚不能准确提问的区域> | <相关 U-n 解决或新证据出现> |

## 当前结论
| 结论 | 状态 confirmed / assumed / refuted / superseded | 证据 | 失效条件 |
|---|---|---|---|
```

两节按需出现；解决或毕业后移出对应表，只留当前有效结论和指针。约 8 KB 后把旧细节转 history / evidence。

## decisions.md / history.md

两文件均按需懒创建（`init` 只建热三件 `TASK.md`、`PLAN.md`、`context/current.md`，首次有决定或路由事件时再创建）。decisions 用 `D-n`、理由、来源和 `active / superseded`；被取代项写由哪个决定取代。history 追加日期、reference、enter / skip / exit / reopen、理由和产物路径；默认不加载。

## SUMMARY.md

```markdown
# 交付总结

## 结果与验证
## 最终有效机制 / 根因
## 被推翻的假设与认知更正
## 关键决定
## 可复用经验与长期文档链接
## 剩余风险与后续项
## 分支、worktree 与合入方式
```

单一明确小改允许使用紧凑版 SUMMARY（仅留「结果与验证」「剩余风险」「分支、worktree 与合入方式」三节）。

## design/<topic>.md

```markdown
# <标题>
> 做什么、为什么、选哪条路。

## 现状与证据
## 契约 / 方案
## 兼容性、取舍与回滚
## 验证策略
## 未决
```

## reviews/<topic>.md（处置记录表）

```markdown
## 处置记录
| ID | 级别 | 摘要 | 状态 | 依据 |
|---|---|---|---|---|
| RF-1 | Blocker | <问题摘要> | fixed | <commit / 复验命令与结果> |
```

## reviews/APPROVED.md

```markdown
# 批准

- 结论：已批准
- 批准指纹：sha256:<运行 task_state.py approval-digest --stamp 写入>
- 依据：<用户确认原话与日期 / 异源审路径>
- 备注：<可选：被放弃备选方案或适用范围>
```
