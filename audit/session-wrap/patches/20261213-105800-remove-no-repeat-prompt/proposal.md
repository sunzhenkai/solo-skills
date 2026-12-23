# 移除双通道拍板中的「不重复展开选项」约束

- target: skills/session-wrap
- mode: update
- patch: 20261213-105800-remove-no-repeat-prompt
- risk: low
- status: proposed

## Intent

删除 `SKILL.md`、`references/plan-synthesis.md`、`tests/test_session_wrap_contract.py` 与 `evals/cases.yaml` 中关于「不重复展开选项 / 分工不重复」的约束及对应测试/评估项；保留「必须调用结构化提问工具」「同轮发出」「自足尾句」「不以空引语结束本轮」与上下文压缩复核约束，不新增其它条款。

## Conflict check

与 `skills/agent-docs/patches/20261213-105800-remove-no-repeat-prompt` 配套，共同移除同类约束；不与其它 Skill 冲突。

## Rationale

「不在正文重复展开选项」容易在提问工具漏调或未渲染时造成悬空对话，移除该约束可消除该类负 ROI 失败模式，并经契约测试与仓级风格检查验证。

## Files

- `skills/session-wrap/SKILL.md`: 移除 L53「、不重复展开选项」
- `skills/session-wrap/references/plan-synthesis.md`: 移除 L35 标题「、分工不重复」及正文「，不在正文重复展开选项」（`正文只保留` → `正文保留`）
- `skills/session-wrap/tests/test_session_wrap_contract.py`: 移除 L95 与 L97 关于不重复展开选项的两条断言
- `skills/session-wrap/evals/cases.yaml`: 同步移除 L71、L76、L80 关于正文不重复展开选项的表述

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261213-105800-remove-no-repeat-prompt/change.patch`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-style && make check-names`
