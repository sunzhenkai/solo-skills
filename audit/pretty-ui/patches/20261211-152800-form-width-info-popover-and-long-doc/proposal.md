# 补齐设置/表单限宽、信息图标收纳去重与长技术阅读页组织护栏

- target: skills/pretty-ui
- mode: update
- patch: 20261211-152800-form-width-info-popover-and-long-doc
- risk: low
- status: proposed

## Intent

在 guardrails.md 新增 G-L7（设置/表单页有上限限宽与全站同类对齐）与 G-O4（信息图标收纳不重复直出内联文本），并在 page.md 补充长技术文档的吸顶 Tab、原文默认折叠与高图形密度约定；不改主流程与评分规则。

## Conflict check

与 ui-kit 的 20261211-152800-settings-width-alignment 配套互补；与现有 rules.md 及 guardrails.md 无冲突。

## Rationale

将真实 Web UI 与长阅读页迭代中反复出现的布局过宽、控件未对齐、信息图标与旁侧文案重复、长文档文字墙问题前置为代码阶段防错护栏。

## Files

- `skills/pretty-ui/references/guardrails.md`
- `skills/pretty-ui/references/guardrails.md`
- `skills/pretty-ui/references/page.md`

## Validation

- `git apply --check --recount skills/pretty-ui/patches/20261211-152800-form-width-info-popover-and-long-doc/change.patch`
- `git diff --check`
- target tests: `python3 -m unittest discover -s skills/pretty-ui/tests`
