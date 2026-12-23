# 新增 agents/openai.yaml 与行为评测用例（Phase 2）

- target: skills/way2ship
- mode: update
- patch: 20261223-215500-phase2-openai-yaml-and-behavior-evals
- risk: low
- status: proposed

## Intent

1. 新增 `agents/openai.yaml`，强调仅手动点名 `/way2ship` 使用的入口契约。
2. 新增 `evals/behavior.json`（3 条用例）：只读分析守住工作区与 git 不变、未点名生产部署脚本保持阻塞、默认分支含非本轮既有领先提交时不得静默连带推送。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；不改动 `SKILL.md` 及 `disable-model-invocation: true`。

## Rationale

补齐高频交付入口的 `agents/openai.yaml` 与核心高风险硬闸的可运行行为评测。

## Files

- skills/way2ship/agents/openai.yaml
- skills/way2ship/evals/behavior.json

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
