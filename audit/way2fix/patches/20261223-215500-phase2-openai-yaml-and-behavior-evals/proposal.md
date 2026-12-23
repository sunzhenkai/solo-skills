# 新增 agents/openai.yaml 与行为评测用例（Phase 2）

- target: skills/way2fix
- mode: update
- patch: 20261223-215500-phase2-openai-yaml-and-behavior-evals
- risk: low
- status: proposed

## Intent

1. 新增 `agents/openai.yaml`。
2. 新增 `evals/behavior.json`（3 条用例）：仅报症状保持只读并输出根因与方案、要求修复时最小修复+补回归测试且不擅自提交 git、同类机制兄弟函数只报告不越界修改。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；纯新增元数据与评测文件。

## Rationale

补齐高频修复入口的 `agents/openai.yaml` 与关键门禁的可运行行为评测。

## Files

- skills/way2fix/agents/openai.yaml
- skills/way2fix/evals/behavior.json

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
