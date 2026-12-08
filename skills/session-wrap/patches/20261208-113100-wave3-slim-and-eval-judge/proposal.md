# Proposal: 精简 session-wrap/SKILL.md 体积并修正 evals/cases.yaml 非标准 judge

- **Target**:
  - `skills/session-wrap/SKILL.md`
  - `skills/session-wrap/evals/cases.yaml`
- **Risk**: low（紧缩与 references 重复的散文并对齐 evals judge 枚举，全部门禁句原样保留）

## Problem
1. `session-wrap/SKILL.md` 达 8,119 B（贴近 8KB 线），多项细则在 `plan-synthesis.md` / `incomplete-abort.md` / `branch-merge.md` 已有完整说明。
2. `evals/cases.yaml` 含 3 处 `judge: qualitative`，不符合 `{deterministic, llm}` 枚举。

## Changes
1. 紧缩 `SKILL.md` 冗余表述，压至 ~6.8 KB，完整保留所有确认门禁与契约锚点。
2. 将 `evals/cases.yaml` 的 3 处 `judge: qualitative` 改为 `judge: llm`。

## Verification
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
- `make check-style`
