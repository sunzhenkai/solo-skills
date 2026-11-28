# 强制 session-wrap 第一轮在正文列出拍板清单

- target: skills/session-wrap
- mode: update
- patch: 20261128-205200-always-inline-decision-checklist
- risk: medium
- status: proposed

## Intent

将 `session-wrap` 第一轮「需要你拍板」从「单靠结构化提问工具、正文不重复列选项」改为「正文始终直接用简明编号列出选项与推荐」，避免模型漏调提问工具或弹窗未显时只留下空引语。非目标：不改变完成度门禁、授权隔离或其它区块格式。

## Conflict check

none（同步更新 `SKILL.md`、`references/plan-synthesis.md`、`evals/cases.yaml` 与 `tests/test_session_wrap_contract.py` 四处，不触发负向断言）

## Rationale

`session-wrap` 原要求「正文不重复、拍板题只放结构化提问工具」，实际执行中模型若在输出引语后命中停止标记（EOS）而漏发工具调用，用户侧就会只看到空引语。改成直接在正文列出简明编号选项与推荐，可从机制上消除漏发。

## Files

- `skills/session-wrap/SKILL.md`：更新「不重复」为「正文必给清单」
- `skills/session-wrap/references/plan-synthesis.md`：同步更新提问规则第 4 条与对应反例
- `skills/session-wrap/evals/cases.yaml`：更新 `plain-language-short-output` 用例期望
- `skills/session-wrap/tests/test_session_wrap_contract.py`：替换「两边不重复列选项」为「正文必给清单」契约断言

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261128-205200-always-inline-decision-checklist/change.patch`
- `git diff --check -- skills/session-wrap/SKILL.md skills/session-wrap/references/plan-synthesis.md skills/session-wrap/evals/cases.yaml skills/session-wrap/tests/test_session_wrap_contract.py`
- `python3 -m unittest discover -s skills/session-wrap/tests`
- `python3 -m unittest discover -s tests`
- `make check-names && make check-style`
