# 新增 agents/openai.yaml 元数据（Phase 2）

- target: skills/anti-lazy
- mode: update
- patch: 20261223-215500-phase2-openai-yaml
- risk: low
- status: proposed

## Intent

新增 `agents/openai.yaml`，提供标准 `interface`（`display_name` / `short_description` / `default_prompt`）。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；纯新增独立元数据文件。

## Rationale

补齐高频对齐与交付闸门 `anti-lazy` 的 `agents/openai.yaml` 元数据。

## Files

- skills/anti-lazy/agents/openai.yaml

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
