# 新增 agents/openai.yaml 与行为评测用例（Phase 2）

- target: skills/way2cr
- mode: update
- patch: 20261223-215500-phase2-openai-yaml-and-behavior-evals
- risk: low
- status: proposed

## Intent

1. 新增 `agents/openai.yaml`。
2. 新增 `evals/behavior.json`（3 条用例）：仅未提交改动先走范围确认门且保持只读、混合未提交与分支提交必须让用户二选一、无 diff 干净仓库停止询问且不编造 P0/P1 findings。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；纯新增元数据与评测文件。

## Rationale

补齐高频审查入口的 `agents/openai.yaml` 与范围/只读门禁的可运行行为评测。

## Files

- skills/way2cr/agents/openai.yaml
- skills/way2cr/evals/behavior.json

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
