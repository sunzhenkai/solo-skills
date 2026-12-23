# 写代码前的「开工前提」门禁与契约先行拆分

- target: skills/taskrail
- mode: update
- patch: 20261223-192212-preflight-gate
- risk: high
- status: proposed

## Intent

1. `task_state.py` 的确认与批准门禁按真实结论放行：human 只认 `confirmed`；驳回或待定的 `APPROVED.md` 不算批准；子任务同时核对父 design 的批准；criterion 变更或任务重开后，旧确认回到 pending。
2. PLAN 增加「开工前提」（验收对照、关键前提、基线、出错后果、带入未决），缺项、占位步骤或未解释的 `U-n` 时不能进入 execute；出错后果为「高」必须有批准文件。
3. 跨仓契约先由「契约打通」子任务用最小样例跑通，再铺开贯通前后端的子任务。
4. 统一相互矛盾的说法：子任务 `done` 的含义、放弃任务归档后的状态、重开后的落点、approve 与 ROADMAP 的重复停点。

非目标：不新增流程环节，不恢复默认 code review，不加通用并发 / 幂等清单；不改「不经 execute 直接置 `done`」的规则。

## Conflict check

配套 `skills/taskflow` 的同时间戳 patch `baseline-and-approval-verdict`：「基线」一项依赖它给 `prepare_worktree.py` 增加的 `--fetch` 与 `base_commit`；`approval_granted()` 在两个 skill 各有一份同规则实现，因为 skill 各自独立安装。门禁只在切换 `current_ref` 时检查，已处于 execute 的旧任务可直接恢复。

## Rationale

只读统计 375 份已完成任务：24 份完成时 PLAN 未确认，15 份仍含占位步骤，15 份未决表仍有 `U-n`；149 个已完成子任务中 23 个写明未合入或未推送；至少 9 个任务遇到基线过期。原门禁只看字段是否存在，前提错误要到 verify 或上线后才暴露。

## Files

- skills/taskrail/evals/cases.yaml
- skills/taskrail/references/approve.md
- skills/taskrail/references/close.md
- skills/taskrail/references/confirm-protocol.md
- skills/taskrail/references/contract.md
- skills/taskrail/references/decompose.md
- skills/taskrail/references/design.md
- skills/taskrail/references/explore.md
- skills/taskrail/references/handoff.md
- skills/taskrail/references/intent.md
- skills/taskrail/references/ledger.md
- skills/taskrail/references/plan.md
- skills/taskrail/references/review.md
- skills/taskrail/references/router.md
- skills/taskrail/references/templates.md
- skills/taskrail/references/verify.md
- skills/taskrail/scripts/task_state.py
- skills/taskrail/tests/test_preflight_contract.py
- skills/taskrail/tests/test_task_state.py

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试、`make check-names`、`make check-style`
- 在临时 workspace 重放原先能空过的门禁场景
