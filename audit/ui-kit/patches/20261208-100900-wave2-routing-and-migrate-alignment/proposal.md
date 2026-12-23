# Proposal: 补齐 ui-kit 静态阅读页分派、新建默认判据、可选专项降级与 migrate.md 对齐

- **Target**:
  - `skills/ui-kit/SKILL.md`
  - `skills/ui-kit/references/migrate.md`
- **Risk**: low（分派规则清晰化与文档路径/枚举同步）

## Problem
1. `pretty-ui` 设为显式点名调用后，`ui-kit` description 与总路由需明确覆盖「静态 HTML 阅读页」以承接自然语言请求。
2. `SKILL.md` L25「新建项目尚无技术栈」未给出可观测默认裁决条件，L52 专项 skill 缺失时无降级说明。
3. `references/migrate.md` 页面 pattern 枚举与 `language.md` 不同步，且 `steps/02-install.md`、`reference/`、`07-review` 缺少 `<kit>/skills/ui-template-apply/` 路径前缀。

## Changes
1. 在 `SKILL.md` 的 `description` 与总路由表补充静态 HTML 阅读页触发词，明确新建项目默认选路判据，并补可选专项 skill 未安装时的主路线兜底。
2. 在 `references/migrate.md` 同步 `language.md` 的页面模式枚举，标明版本以模板仓 `package.json` 为基线，并为模板仓内部路径补齐 `<kit>/skills/ui-template-apply/` 前缀。

## Verification
- `python3 -m unittest discover -s skills/ui-kit/tests -p 'test_*.py'`
- `make check-names && make check-style`
