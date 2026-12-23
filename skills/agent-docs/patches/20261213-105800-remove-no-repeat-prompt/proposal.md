# 移除「正文与提问框不重复」约束

- target: skills/agent-docs
- mode: update
- patch: 20261213-105800-remove-no-repeat-prompt
- risk: low
- status: proposed

## Intent

删除 `skill-authoring.md` 与 `review.md` 中关于「有结构化提问工具时正文与提问框不重复 / 避免重复列选项」的约束，并同步移除 `test_agent_docs_contract.py` 中对应断言。不新增替代规则，不改动其它写作/评审规范。

## Conflict check

与 `skills/session-wrap/patches/20261213-105800-remove-no-repeat-prompt` 配套，共同移除同类约束；不与其它 Skill 冲突。

## Rationale

「正文省略选项依赖提问框」在提问工具漏调或未渲染时会直接导致回复悬空打断对话，多次复发且收益小于风险；移除该约束可消除该类负 ROI 失败模式，并经契约测试验证。

## Files

- `skills/agent-docs/references/skill-authoring.md`: 移除 L52「有结构化提问工具时正文与提问框不重复」短语
- `skills/agent-docs/references/review.md`: 移除 L38「宿主有结构化提问工具时，正文与提问框是否避免重复列选项」检查项
- `skills/agent-docs/tests/test_agent_docs_contract.py`: 同步移除 L147 的 `"结构化提问工具"` 断言

## Validation

- `git apply --check --recount skills/agent-docs/patches/20261213-105800-remove-no-repeat-prompt/change.patch`
- `python3 -m unittest discover -s skills/agent-docs/tests -p 'test_*.py'`
- `make check-style && make check-names`
