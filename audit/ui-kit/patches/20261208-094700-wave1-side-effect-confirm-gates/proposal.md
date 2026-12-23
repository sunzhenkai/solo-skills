# Wave 1：为 ui-kit 模板路线补齐克隆、装依赖、覆盖升级与删旧件确认门禁

- target: skills/ui-kit
- mode: update
- patch: 20261208-094700-wave1-side-effect-confirm-gates
- risk: high
- status: proposed

## Intent

在 `SKILL.md` 及 `references/{init,migrate,update,verify}.md` 补齐副作用前置确认门禁：克隆模板仓、安装 npm/pip/Playwright 依赖、`--init`/`--upgrade` 覆盖写盘与 `migrate` 删除旧业务组件前先展示范围并取得用户确认。

## Conflict check

与现有 `test_ui_kit_contract.py` 全部断言兼容。

## Rationale

原模板路线多处直接执行依赖安装、覆盖升级与删除业务组件，缺少副作用确认门禁。

## Files

- `skills/ui-kit/SKILL.md`
- `skills/ui-kit/references/init.md`
- `skills/ui-kit/references/migrate.md`
- `skills/ui-kit/references/update.md`
- `skills/ui-kit/references/verify.md`

## Validation

- `git apply --check --recount skills/ui-kit/patches/20261208-094700-wave1-side-effect-confirm-gates/change.patch`
- `python3 -m unittest discover -s skills/ui-kit/tests -p 'test_*.py'`
