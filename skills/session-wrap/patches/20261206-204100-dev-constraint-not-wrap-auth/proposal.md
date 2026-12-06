# 明确开发期阶段约束不替代收尾第一轮拍板

- target: skills/session-wrap
- mode: update
- patch: 20261206-204100-dev-constraint-not-wrap-auth
- risk: low
- status: proposed

## Intent

在 `session-wrap` 中补齐防呆边界：开工方案、`PLAN.md` 或前序轮次中的阶段性约束（如「只提交到任务分支，不 push、不合并」）仅约束开发阶段，不视为本轮收尾的已确认授权；进入收尾时仍须在第一轮保持只读、重新亮出完整收尾清单（含推送、合入、发版/重装与清理选项）等用户拍板。

## Conflict check

none。强化 `SKILL.md`「先确认后动手」与 `references/branch-merge.md`「用户习惯」边界，与既有授权隔离及完整决策空间规则完全一致。

## Rationale

实战中发现：当任务 `PLAN.md` 写有开发期约束（如「只提交到任务分支，不 push、不合并」）时，执行 `/session-wrap` 容易把该约束误判为本轮收尾的“已确认范围”，从而跳过第一轮确认直接提交，并把推送、合入、重装、清理 worktree 与关单静默归为「按确认未做」，导致已验证完成的任务停在半路。

## Files

- `skills/session-wrap/SKILL.md`：在「先确认后动手」中明确开发期阶段性约束不作为收尾授权，也不跳过第一轮亮清单拍板。
- `skills/session-wrap/references/branch-merge.md`：在「1. 只读核对」的「用户习惯」条目中明确开发期约束进入收尾时须按当前完成态重新纳入拍板。
- `skills/session-wrap/references/plan-synthesis.md`：在「反例」末尾补充对应反例。
- `skills/session-wrap/tests/test_session_wrap_contract.py`：新增 `test_dev_phase_constraints_do_not_bypass_wrap_confirmation` 契约测试。

## Validation

- `git diff --check -- skills/session-wrap`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names`
- `make check-style`
