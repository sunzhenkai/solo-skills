# 加固 way2ship 防卡死与现场异态分流门禁

- target: skills/way2ship
- mode: update
- patch: 20261202-135000-harden-anti-stall-gates
- risk: medium
- status: proposed

## Intent

在保留 `way2ship` 仅手动触发与常规闭环自动执行到底的前提下，补齐以下防卡死与分流规则：
1. 缩小范围护栏至超出用户明确目标范围的变更；
2. 规定慢测试等待收敛且验证未全绿前不提前加载收尾/提交 skill、不在等待期间空转结束本轮；
3. 明确常规场景按内联清单核对、仅遇复杂边缘场景按需展开下游细则；
4. 区分本轮命令临时副产物与原有无关脏文件，并将默认分支领先远端含非本轮既有提交纳入连带推送确认；
5. 新增硬闸提问防空壳约束，保证停下确认时正文自带单行编号选项且提问工具同轮发出，并要求汇报使用相对仓库根短路径。

非目标：不回退常规闭环自动执行到底的主流程，不改动其他无关 skill。

## Conflict check

配套 `skills/session-wrap/patches/20261202-135001-prevent-empty-prompt-stall/` 同步加固双通道拍板的同轮防空壳约束，职责无冲突。

## Rationale

实战中曾出现验证未完提前加载下游 skill 导致半途等待空转、临时生成物误触发高风险停顿，以及硬闸停下时仅输出“请选择：”而未附选项导致对话卡死；通过内联常规核对、细化异态分流与强制正文自带选项可消除上述卡点，并由契约测试与 eval 案例守卫。

## Files

- `skills/way2ship/SKILL.md`：更新范围护栏、自动衔接、现场异态分流、硬闸提问防空壳与交付汇报短路径规则
- `skills/way2ship/tests/test_way2ship_contract.py`：新增 `test_anti_stall_guards_and_edge_case_triage` 守护新增规则
- `skills/way2ship/evals/cases.yaml`：新增 `preexisting-unpushed-main-and-gate-prompt-safety` 边界案例

## Validation

- 应用前：`git apply --check --recount skills/way2ship/patches/20261202-135000-harden-anti-stall-gates/change.patch`
- 应用后：`git diff --check -- skills/way2ship`、`python3 -m pytest skills/way2ship/tests -q`、`make check-names`、`make check-style`
