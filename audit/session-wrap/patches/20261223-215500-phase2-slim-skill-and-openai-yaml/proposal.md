# 瘦身 SKILL.md 并新增 agents/openai.yaml（Phase 2）

- target: skills/session-wrap
- mode: update
- patch: 20261223-215500-phase2-slim-skill-and-openai-yaml
- risk: low
- status: proposed

## Intent

1. `SKILL.md`：将已在 `references/plan-synthesis.md`、`branch-merge.md`、`incomplete-abort.md` 详述的重复举例下沉，正文从 8,100 B 精简至 6,955 B（留出 >1.2 KB 空间），全部契约锚点完整保留。
2. 新增 `agents/openai.yaml`：补充标准 `interface`（`display_name` / `short_description` / `default_prompt`）。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；全部 23 项 `test_session_wrap_contract.py` 文本锚点均保留。

## Rationale

解除 `SKILL.md` 逼近 8,192 B 上限的维护压力，并补齐高频入口的 `agents/openai.yaml` 元数据。

## Files

- skills/session-wrap/SKILL.md
- skills/session-wrap/agents/openai.yaml

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
