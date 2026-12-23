# 补齐 description 触发句与行为评测用例（Phase 2）

- target: skills/agent-roster
- mode: update
- patch: 20261223-215500-phase2-description-and-behavior-evals
- risk: low
- status: proposed

## Intent

1. `SKILL.md`：`description` 末尾补齐正向 WHEN 触发句（“需委派外部 agent、查管名册或跨模型编排时使用”），保持全文 <= 7700 B 且无反向表述。
2. 新增 `evals/behavior.json`（3 条宿主无关用例）：未知 Endpoint 不自任执行、脏工作目录阻塞可写委派、flow 模式未确认分配前不得改代码或委派。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；保留 `test_flow_contract.py` 的 7700 B 上限、`gate_lines.txt` 与全部不变量锚点。

## Rationale

提升自然语言发现准确度，并补齐 `agent-roster` 核心不变量的可运行行为评测覆盖。

## Files

- skills/agent-roster/SKILL.md
- skills/agent-roster/evals/behavior.json

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
