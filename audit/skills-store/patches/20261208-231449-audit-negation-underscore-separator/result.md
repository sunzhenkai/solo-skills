# result

## 状态

applied（2026-12-08）

## 验证摘要

- 单测：`python3 -m pytest skills/skills-store/tests/test_skills_store_contract.py -q`
  → 51 passed（新增 1 例：`test_bypass_approval_snake_case_negation_passes`，
  覆盖 `do_not_bypass` 与 `not_skip` 两种下划线写法）
- 既有守卫未回退：`test_bypass_approval_negation_passes`、
  `test_bypass_approval_unconditional_still_blocks` 等全通过
- 真实样本：对 session-wrap 新 revision（426fa84）的 checkout 重跑
  `audit-skill.sh` → 通过（exit 0，0 阻断 0 警告），此前为
  `[BLOCK] bypass_approval (tests/test_session_wrap_contract.py:261)`
- 正例未放宽：`bypass the approval gate` 仍 BLOCK（exit 2）
- 仓级门禁：`make check-names` / `make check-style` 通过；
  `python3 -m pytest skills tests -q` → 801 passed, 3 skipped
