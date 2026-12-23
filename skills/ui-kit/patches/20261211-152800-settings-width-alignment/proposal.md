# 对齐 settings 页面模式加宽阶梯与同类设置页一致性

- target: skills/ui-kit
- mode: update
- patch: 20261211-152800-settings-width-alignment
- risk: low
- status: proposed

## Intent

明确 language.md §9 中 settings 模式默认 42rem 居中窄列、需加宽时升至 width="form"（max-w-4xl）而非 full 全宽，且全站同类设置页宽度与控件尺寸保持一致。

## Conflict check

与 pretty-ui 的 20261211-152800-form-width-info-popover-and-long-doc 配套；与现有模板宽度枚举一致，无冲突。

## Rationale

补齐 42rem 窄列与全宽之间的设置页加宽口径，避免加宽请求直接拉满整屏或只改单页导致全站设置页割裂。

## Files

- `skills/ui-kit/references/language.md`

## Validation

- `git apply --check --recount skills/ui-kit/patches/20261211-152800-settings-width-alignment/change.patch`
- `git diff --check`
- target tests: `python3 -m unittest discover -s skills/ui-kit/tests`
