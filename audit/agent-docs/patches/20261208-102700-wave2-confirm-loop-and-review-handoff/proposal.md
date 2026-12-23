# Proposal: 收紧 agent-docs 写入确认与路径分工、补齐自修闭环与 review 交接

- **Target**:
  - `skills/agent-docs/SKILL.md`
  - `skills/agent-docs/references/agents-md.md`
  - `skills/agent-docs/references/review.md`
  - `skills/agent-docs/evals/cases.yaml`
- **Risk**: low（流程自洽性修复与评估元数据对齐）

## Problem
1. `SKILL.md:64`「直接执行」弱化了写入范围确认；第 3–4 步未标明仅适用于写入路径（只读 `review` 跳过），第 6 步未区分只读 `review` 省略文件清单。
2. `references/agents-md.md` 第 4 步缺少命令/路径检查失败后的自修复验闭环。
3. `references/review.md` 发现模板缺少证据类型（事实/推断/未知）与总结盲区槽位，且未说明 `review → skill-upgrader` 交接时的采纳确认与按问题拆 patch 规则。
4. `evals/cases.yaml` 使用了非标准值 `judge: qualitative`。

## Changes
1. 在 `SKILL.md` 标明第 3–4 步仅用于写入路径，去除 L64「直接执行」绕过表述，并在第 6 步区分只读 `review` 交付。
2. 在 `references/agents-md.md` 第 4 步补充校验失败自修复验与两轮止损闭环。
3. 在 `references/review.md` 补全证据类型、盲区摘要槽位与 `review → skill-upgrader` 采纳/拆 patch 交接要求。
4. 将 `evals/cases.yaml` 中两处 `judge: qualitative` 改为标准值 `judge: llm`。

## Verification
- `python3 -m unittest discover -s skills/agent-docs/tests -p 'test_*.py'`
- `make check-names && make check-style`
