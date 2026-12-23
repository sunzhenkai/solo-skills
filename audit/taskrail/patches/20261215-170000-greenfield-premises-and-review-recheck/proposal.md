# 在 taskrail 补充新产品方案四前提核对与异源评审防自标闭合规则

- target: skills/taskrail
- mode: update
- patch: 20261215-170000-greenfield-premises-and-review-recheck
- risk: medium
- status: proposed

## Intent

1. 在 `references/grill.md` 补充新建独立产品/从零技术方案（尚无既有代码仓约束）的首轮前沿核对项：先冻结「许可与商用形态、分发渠道约束、单机/服务端边界、扩展/插件定位」四类根基前提，再展开技术栈选型与详细设计，防止方案写完后因补齐前提全盘推倒。
2. 在 `references/review.md` 明确外部/异源评审 Blocker / Major 的处置状态边界：作者同会话修订后、在原评审方复核或实跑重验通过前记为 `fixed-pending-recheck`（或显式注明待复审），不得由作者单方面宣称已彻底闭环。
3. 在既有契约测试中补齐两条守卫断言。

非目标：不改变 `taskrail` 入口分诊、动态路由、`TASK.md` 字段契约或 `review` 默认跳过策略。

## Conflict check

none（不触碰 `SKILL.md` 体积上限，不在 `references/review.md` 引入 `` `F-n` ``，与现有全部契约测试兼容）。

## Rationale

从零设计的跨端产品方案最易在商业许可、商店沙箱、服务端职责与扩展机制未前置确认时选错主栈导致整稿重做；同时，作者在同会话内修订评审问题后直接标 `fixed` 并宣称全闭环，会掩盖纸面修复与新引入反例。以极简规则补齐这两处盲点并配单测守卫，零常驻 `SKILL.md` 预算开销（两文件均为按需加载 reference）。

## Files

- `skills/taskrail/references/grill.md`：执行方法补充从零独立产品方案四类根基前提的首轮前沿核对
- `skills/taskrail/references/review.md`：执行方法第 3 条补充 `fixed-pending-recheck` 与禁作者单方面宣称彻底闭合规则
- `skills/taskrail/tests/test_grill_self_answer.py`：新增 `test_greenfield_product_premises_checked_early` 断言
- `skills/taskrail/tests/test_taskrail_contract.py`：新增 `test_review_forbids_author_unilateral_closure` 断言

## Validation

- `git apply --check --recount skills/taskrail/patches/20261215-170000-greenfield-premises-and-review-recheck/change.patch`
- `git diff --check -- skills/taskrail/references skills/taskrail/tests`
- `python3 -W error -m unittest discover -s skills/taskrail/tests`
- `make check-names check-style`
