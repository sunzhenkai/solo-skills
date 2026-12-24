# 在独立 worktree 验证草稿后生成 patch

- target: skills/skill-upgrader
- mode: update
- patch: 20261223-195531-test-before-apply
- risk: medium
- status: proposed

## Intent

Git 托管的 update / self-upgrade 先在独立 worktree 起草并跑验收，从通过的草稿生成 change.patch。在目标工作区正向校验并按风险确认后应用，保留应用后复验。

## Conflict check

沿用现有风险分级、单目标范围和首次尝试应用后的审计规则。受管快照和 evolve 保留各自流程。工作流的机械生成命令取代手写 hunk 排错清单，同步替换对应门禁锁。

## Rationale

在应用前发现契约或体量不达标，可在同一提案修复。正向校验能验证目标基线仍可接收改动。

## Files

- skills/skill-upgrader/SKILL.md 更新工作流入口
- skills/skill-upgrader/references/workflow.md 规定隔离起草、验证、生成和应用顺序
- skills/skill-upgrader/references/patch-protocol.md 区分草稿失败与应用失败，分开记录验证结果
- skills/skill-upgrader/evals/cases.yaml 对齐核心案例
- skills/skill-upgrader/evals/behavior.json 验证确认前已在独立 worktree 测试且目标文件未变
- skills/skill-upgrader/tests/gate_lines.txt 锁定新门禁
- skills/skill-upgrader/tests/test_skill_upgrader_contract.py 守卫顺序及失败处理

## Validation

- 在独立 worktree 跑 python3 -m pytest skills tests -q、make check-names check-style 和 python3 scripts/run_behavior_evals.py --agent claude --skill skill-upgrader
- 正向 git apply --check --recount，应用后核对文件、git diff --check、测试和仓级门禁
