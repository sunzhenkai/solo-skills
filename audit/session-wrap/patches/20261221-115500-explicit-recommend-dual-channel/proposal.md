# 明确双通道正文自足与「按推荐做」编号边界

- target: skills/session-wrap
- mode: update
- patch: 20261221-115500-explicit-recommend-dual-channel
- risk: medium
- status: proposed

## Intent

加固 `session-wrap` 第一轮双通道拍板的正文自足契约：要求「需要你拍板」按「拟执行 / 本次暂不做」标明每条推荐动作（不留只问「是否……」的中性条目）、尾句显式列出「按推荐做」涵盖的编号范围、禁用「通过下方选择项」等控件依赖引语，并要求提问工具首位推荐项与正文分组完全一致。非目标：不改变完成度裁决、授权隔离与二轮执行流程。

## Conflict check

与 `wrap-all` 的配套修订（Vault Audited，基线 `v12`）保持完全一致；不与现有 `session-wrap` 规则、`taskrail` 或 `commit-push` 冲突。

## Rationale

上游集成调用（如编排型收尾流程）在复用 `session-wrap` 时，容易只列中性问句并在尾句写「确认『按推荐做』或通过下方选择项拍板」，一旦漏调弹窗或只读正文就无法判断「按推荐做」涵盖哪些编号。明确正文自足与编号范围不变量并用契约测试守卫，可同时兜底单用与被集成场景。

## Files

- `skills/session-wrap/SKILL.md`: 强化 §4「双通道拍板」正文必须按「拟执行 / 本次暂不做」标明推荐动作并在尾句显式列明编号范围
- `skills/session-wrap/references/plan-synthesis.md`: 补充双通道正文自足、禁中性问句与「通过下方选择项」引语、弹窗首位推荐与正文 1:1 一致及反例，并在示例 C 演示编号范围尾句
- `skills/session-wrap/tests/test_session_wrap_contract.py`: 为上述不变量补充契约断言
- `skills/session-wrap/evals/cases.yaml`: 在多动作双通道案例中同步补充对应 `must` / `must_not`

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261221-115500-explicit-recommend-dual-channel/change.patch`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-style && make check-names`
