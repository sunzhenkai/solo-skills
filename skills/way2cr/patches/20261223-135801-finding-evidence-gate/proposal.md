# 审查候选逐条复核，P0/P1 必须带证据

- target: skills/way2cr
- mode: update
- patch: 20261223-135801-finding-evidence-gate
- risk: medium
- status: proposed

## Intent

引擎或 subagent 交回的发现按「候选」处理，主流程汇总前逐条复核四项：论断成立、触发可达、非有意设计、建议相称。结论写入 `comments[].evidence`：

- `level`：`reproduced`（已复现）/ `traced`（已追踪）/ `unconfirmed`（待确认）。
- `detail`：复现命令与结果，或 `file:line` 链路。

`render` / `write` 对缺 `level` 或 `detail` 的 P0/P1 返回 `missing_evidence`，并在报告里标出。旧的 result JSON 没有 `evidence` 仍可渲染。

非目标：不改变 P0~P3 定义，不要求 P2/P3 必填证据。

## Conflict check

none

## Rationale

候选直接进报告时，事实错误、不可达触发条件和有意设计会混入正式结论，用户要自己再核一遍。把复核项写成表格，并由脚本检查 P0/P1 字段，漏做时能被发现。

验效标准：改前报告里没有证据字段 → 改后 P0/P1 缺证据会列入 `missing_evidence` → 后续审查中，用户或作者推翻的 P0/P1 条数应下降。

## Files

- `skills/way2cr/SKILL.md`：第 4 步加入逐条复核
- `skills/way2cr/references/builtin-review.md`：第 6 节增加复核表与 `evidence` 说明
- `skills/way2cr/scripts/reviewctl.py`：`evidence` 归一化、渲染与 `missing_evidence`
- `skills/way2cr/evals/cases.yaml`：新增 `findings-verified-before-report`
- `skills/way2cr/tests/`：对应单测与契约断言

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
