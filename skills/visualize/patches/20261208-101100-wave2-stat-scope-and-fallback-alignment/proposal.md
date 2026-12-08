# Proposal: 统一 visualize 统计口径缺失规则、前置 routing.md 指针并对齐 pretty-ui 单文件降级

- **Target**:
  - `skills/visualize/SKILL.md`
  - `skills/visualize/references/brief.md`
  - `skills/visualize/references/verify.md`
  - `skills/visualize/references/routing.md`
- **Risk**: low（三方口径统一与单文件降级对齐）

## Problem
1. 缺失「统计口径」在 `SKILL.md` 要求追问、`brief.md` 要求标「口径未知」不追问、`verify.md` 仅列「推断、示意、不详」，存在三方口径冲突。
2. `SKILL.md` 第 2 步选主形态未直接指向 `references/routing.md`，需经 `brief.md` 二跳。
3. `routing.md` 降级到 `pretty-ui` 时未与 `pretty-ui/references/page.md` 对齐独立单文件输出（免建根 `index.html`）。

## Changes
1. 统一缺失统计口径口径：核心事实缺失向用户要，原文未写统计口径且不影响核心结论时直接标「口径未知（不详）」，在 `verify.md` 明确「不详（含口径未知）」计入通过。
2. 在 `SKILL.md` 第 2 步前置 `[references/routing.md](references/routing.md)` 第 2 节主形态选择指针。
3. 在 `routing.md` 第 4 节明确降级到 `pretty-ui` 时直接输出到 `<输出目录>/<slug>.html` 单文件，不额外建根 `index.html`。

## Verification
- `python3 -m unittest discover -s skills/visualize/tests -p 'test_*.py'`
- `make check-names && make check-style`
