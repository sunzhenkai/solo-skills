# 加固 session-wrap 双通道拍板同轮防空壳约束

- target: skills/session-wrap
- mode: update
- patch: 20261202-135001-prevent-empty-prompt-stall
- risk: medium
- status: proposed

## Intent

加固 `session-wrap` 双通道拍板规则：要求结构化提问工具必须与正文同轮发出，未触发工具时正文以单行编号列出推荐与备选并提示回复编号，确保正文自带可回复索引而不以“请选择：”等空引语结束本轮。

非目标：不改变第一轮先确认后执行的原则、授权隔离规则或终态口径。

## Conflict check

配套 `skills/way2ship/patches/20261202-135000-harden-anti-stall-gates/` 同步加固硬闸提问防空壳约束，职责无冲突。

## Rationale

若模型依赖结构化提问工具却未同轮调用，而正文又只留“请选择：”等空引语，会导致用户端完全卡死；强制同轮发出且正文自带单行编号索引可彻底消除该死锁，并由契约测试守卫。

## Files

- `skills/session-wrap/SKILL.md`：更新「双通道拍板」要求，补充同轮发出与防空引语兜底
- `skills/session-wrap/references/plan-synthesis.md`：同步更新「双通道协作」细则与对应反例
- `skills/session-wrap/tests/test_session_wrap_contract.py`：新增 `同轮发出` 与 `不以空引语结束本轮` 契约断言

## Validation

- 应用前：`git apply --check --recount skills/session-wrap/patches/20261202-135001-prevent-empty-prompt-stall/change.patch`
- 应用后：`git diff --check -- skills/session-wrap`、`python3 -m pytest skills/session-wrap/tests -q`、`make check-names`、`make check-style`
