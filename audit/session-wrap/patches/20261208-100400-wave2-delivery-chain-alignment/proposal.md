# Proposal: 对齐 session-wrap 轮次语义、提问授权、脏主工作区默认策略与上下游衔接

- **Target**:
  - `skills/session-wrap/SKILL.md`
  - `skills/session-wrap/references/incomplete-abort.md`
  - `skills/session-wrap/references/plan-synthesis.md`
  - `skills/session-wrap/references/branch-merge.md`
  - `skills/session-wrap/references/detour-review.md`
- **Risk**: low（文档细化与消歧，不放宽任何确认门禁）

## Problem
1. 未完成路径选「暂停挂起 / 彻底放弃」需先定方向、再确认具体保现场/撤场动作、最后执行（三轮），正文笼统称「默认两轮」且 `incomplete-abort.md` 误称「第二轮汇报」。
2. `SKILL.md`「外部或不可逆动作一项一题」与 `plan-synthesis.md`「多个暂缓可选追加项用多选勾选」存在表层歧义。
3. `branch-merge.md` 默认分支主工作区无重叠脏改动时给 ①② 并列但未定唯一默认。
4. `SKILL.md` 调用 `commit-push` 时未明说仅提交模式，且未显式声明 `/way2ship` 受控复用的边界；`detour-review.md` 缺少系统性摩擦升级到 `way2better` 的指针。

## Changes
1. 明确完成态两轮与未完成暂停/放弃三轮，更新 `incomplete-abort.md` 节标题与 `plan-synthesis.md` 示例 B。
2. 明确暂缓可选追加项在提问工具中可用多选卡片呈现，但每项勾选仍保持独立授权。
3. 在 `branch-merge.md` 确立「优先临时集成 worktree 合入推远端（附 `git pull --ff-only` 提示）；无远端或纯本地回退 `stash → merge → pop`」的唯一默认。
4. 在 `SKILL.md` 明确调用 `commit-push` 默认走仅提交模式并声明 `/way2ship` 受控复用接口；在 `detour-review.md` 补 `way2better` 升级指针。

## Verification
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
- `make check-names && make check-style`
