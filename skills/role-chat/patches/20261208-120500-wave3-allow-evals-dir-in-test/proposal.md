# Proposal: 允许 role-chat 顶层存在 evals/ 目录

- **Target**: `skills/role-chat/tests/test_role_chat_contract.py`
- **Risk**: low（同步测试允许新增的 `evals/` 目录）

## Problem
补齐 `skills/role-chat/evals/cases.yaml` 后，`test_only_installable_and_dev_dirs_present` 仍只放行 `SKILL.md/references/tests`。

## Changes
- 在 `test_only_installable_and_dev_dirs_present` 中将 `evals` 加入允许集合。
