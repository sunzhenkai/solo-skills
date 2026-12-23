# 对齐 SKILL.md 与契约测试的 2 处字面表述

- target: skills/session-wrap
- mode: update
- patch: 20261201-172530-align-contract-assertions
- risk: low
- status: proposed

## Intent

修复上一轮 patch 应用后暴露的 2 处契约测试字面偏差：
1. `skills/session-wrap/SKILL.md` 恢复「第一轮只做只读排查与列清单」字样；
2. `skills/session-wrap/tests/test_session_wrap_contract.py` 将 `RELEASE` 的断言对齐为原文「影响面可控（如个人/内网/单维护者项目）且原始场景已验证闭环」。

## Conflict check

none（接续 `20261201-172246-dirty-main-merge-and-ssot-cleanup`）

## Rationale

`test_no_action_without_confirmation` 与 `test_low_gate_direct_merge_cleanup_and_release_recommendation` 对这两处字符串有精确断言，对齐后即可通过全部测试。

## Files

- `skills/session-wrap/SKILL.md`：补回「只做」一词
- `skills/session-wrap/tests/test_session_wrap_contract.py`：对齐 `RELEASE` 括号原文

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261201-172530-align-contract-assertions/change.patch`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
