# 改名为 deliver

- target: skills/deliver
- mode: update
- patch: 20261201-152930-rename-to-deliver
- risk: low
- status: proposed

## Intent

将 `skills/ship` 改名为 `skills/deliver`，避免与 Claude Code（v2.1.330+）内置 `/ship` 命令冲突导致自定义 skill 无法加载。

## Conflict check

仓库内无其他 skill 引用 `ship`，已同步更新 `README.md` 与 `archive/README.md` 改名登记表，无冲突。

## Rationale

`ship` 与上游内置 `/ship` 同名被跳过；更名为 `deliver` 后保留单会话闭环交付入口定位与全部契约，开箱不冲突。

## Files

- `skills/deliver/SKILL.md`
- `skills/deliver/evals/cases.yaml`
- `skills/deliver/tests/test_deliver_contract.py`

## Validation

- `python3 -m pytest skills tests -q`
- `make check-names && make check-style`
