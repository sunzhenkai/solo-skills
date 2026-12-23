# 新增 agents/openai.yaml 元数据（Phase 2）

- target: skills/taskrail
- mode: update
- patch: 20261223-215500-phase2-openai-yaml
- risk: low
- status: proposed

## Intent

新增 `agents/openai.yaml`，提供标准 `interface`（`display_name` / `short_description` / `default_prompt`），与仓内既有 5 个 skill 格式一致。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

叠加于同仓未提交前置 patch `20261223-213200-hardening-gates-0a`、`20261223-213800-approval-fingerprint-0b` 与 `20261223-214600-phase1-consistency-evidence-and-docs`，仅新增独立文件，无重叠改动。

## Rationale

补齐核心高频入口 `taskrail` 的 `agents/openai.yaml` 元数据。

## Files

- skills/taskrail/agents/openai.yaml

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
