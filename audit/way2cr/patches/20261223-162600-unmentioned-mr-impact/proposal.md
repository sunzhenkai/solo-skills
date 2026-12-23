# 补齐 MR 未提及影响面的反向核验

- target: skills/way2cr
- mode: update
- patch: 20261223-162600-unmentioned-mr-impact
- risk: medium
- status: proposed

## Intent

在 `references/builtin-review.md` 第 4 节新增第 3 项「MR 未提及的影响面核验」：改动共享定义时反查全部使用方（超过 10 处时优先核查对外入口、鉴权边界与序列化出参），放宽解析/校验或新增兼容分支时用异常输入对照基线，避免只核对 MR 显式声明而漏报隐性副作用。非目标：不改变第 1–3 节流程、证据门分级与效率预算。

## Conflict check

none

## Rationale

既有第 4 节只覆盖「MR 显式论据证伪」与「持久化状态生命周期」，在共用结构体新增出参字段波及其他入口、以及兼容分支把错误对象静默当空列表两类缺陷上出现漏报；盲审对照显示加入该条款后两类缺陷均可检出，且耗时仅增约半分钟；补充 10 处以上扇出收敛边界可防止改基础类型时全量展开拖慢审查。

## Files

- `skills/way2cr/references/builtin-review.md`：第 4 节新增第 3 项反向核验及扇出收敛边界
- `skills/way2cr/evals/cases.yaml`：新增 `unmentioned-impact-and-relaxed-parsing` 案例
- `skills/way2cr/tests/test_skill_contract.py`：新增 `test_unmentioned_mr_impact_checks` 契约守卫

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
