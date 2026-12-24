# L6 剪枝门补充 L5 保底回落边界（防首次跑通的可复用主流程蒸发）

- target: skills/way2better
- mode: update
- patch: 20261224-151330-l6-fallback-l5-practice
- risk: medium
- status: proposed

## Intent

在 `skills/way2better/references/leverage-and-routing.md` 中明确 L5 与 L6 的交界：首次跑通、未来明确会复用的多步主流程或临时脚本在未达 L3（≥2 次独立证据）固化门槛时，保底回落 L5（既有知识库套路页/专题），而非直接归入 L6 丢弃。不改变 L3 固化门槛与 L1–L6 层级结构。

## Conflict check

与 `skills/way2better/SKILL.md` 及仓内其他 Skill 无冲突；配套收尾编排侧（私有 `memory-wrap`、`wrap-all`）同步补齐重来加速检验门与 L5 保底口径。

## Rationale

单次任务中若包含首次跑通的复杂端到端流程或临时脚手架，机械套用 L3 ≥2 次门槛并归入 L6 会导致该流程既不固化为 Skill 也不沉淀为可检索套路页，下次仍需重造轮子。补齐 L5 保底边界后可由契约测试直接守卫。

## Files

- `skills/way2better/references/leverage-and-routing.md`：L5 适用门槛补充首次跑通可复用主流程/临时脚本保底落点；L6 反模式警示补充防止未满 L3 直接丢进 L6 而未回落 L5。
- `skills/way2better/tests/test_way2better_contract.py`：新增守卫断言验证上述 L5/L6 边界。

## Validation

- `git apply --check --recount audit/way2better/patches/20261224-151330-l6-fallback-l5-practice/change.patch`
- `python3 -m unittest discover -s skills/way2better/tests -p 'test_*.py'`
- `make check-names && make check-style`
