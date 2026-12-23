# 审查期间 MR 已变化

- Date: 2026-12-23
- Kind: pattern
- Skill: way2cr

## Context

两次 `builtin` MR 审查，拉取代码后没有再查远端；较慢的一次从拉取到发评论约 1 小时 42 分。

## What happened

- 审查 A：报告给出前 MR 已多 1 个 commit 并合并，其中 1 条发现已在新 commit 修复。
- 审查 B：发评论前 MR 已多 2 个 commit，另一位 reviewer 先提出了相同的 2 条 P1，作者已答复修复。
- 对照：另一次由 Codex 执行的审查在发布前核对了 MR 状态与 HEAD，没有出现过期结论。

## Lesson

拉取时记录审查 SHA，出报告前和发布前各比对一次状态、HEAD 与讨论数；变化时只重核增量触及的条目。已固化为 `check-mr` 与 `publish`。

验效：发布后被指出「已修复」或「已有人提过」的条目数为 0。
