# Wave 1：关闭 architect 与 product-manager 角色文件的写盘后门

- target: skills/role-chat
- mode: update
- patch: 20261208-094900-wave1-close-write-backdoor
- risk: high
- status: proposed

## Intent

移除 `references/roles/architect.md:38` 与 `product-manager.md:38` 中的「除非用户明确要」写盘豁免，统一为退出陪练并交回正式写作/可视化流程，并在单测增加守卫断言。

## Conflict check

与现有 `test_role_chat_contract.py` 全部断言兼容。

## Rationale

`role-chat/SKILL.md:12,88` 明确绝对只读不落盘，原两个角色文件留有写盘后门直接冲突。

## Files

- `skills/role-chat/references/roles/architect.md`
- `skills/role-chat/references/roles/product-manager.md`
- `skills/role-chat/tests/test_role_chat_contract.py`

## Validation

- `git apply --check --recount skills/role-chat/patches/20261208-094900-wave1-close-write-backdoor/change.patch`
- `python3 -m unittest discover -s skills/role-chat/tests -p 'test_*.py'`
