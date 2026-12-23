# 修复 run_status 失败态漏判并增加 smoke 回复精确校验（重制版）

- target: skills/agent-roster
- mode: update
- patch: 20261215-165700-run-status-failed-and-smoke-check
- risk: medium
- status: proposed

## Intent

替代因生成转义失误失败并已回滚的 `20261215-165500-run-status-failed-and-smoke-check`。修复 `scripts/run_status.py` 将 ACP 协议错误（JSON-RPC `error`、适配器 `threadStatus: systemError`、正文为结构化错误 JSON）误判为 `done` / `truncated` / `timed-out` 的缺陷，新增高优先级 `failed` 状态并透出错误摘要；同步让 `smoke` 模式严格校验最终文本为 `ok`；同步更新 `delegate.py`、`retry_check.py`、`references/delegation-contract.md` 状态枚举与 `tests/test_scripts_reliability.py` 回归单测。

非目标：不改变 `acpx` 调用参数、权限档位或既有五条不变量。

## Conflict check

none（不改动 `tests/gate_lines.txt` 锁定的任何门禁句；`collect_handoff.py` 仅放行 `done`，天然拒绝 `failed`）。

## Rationale

实测中部分 ACP 适配器在模型不可用（HTTP 400）时把错误 JSON 写入 `agent_message_chunk` 并返回 `stopReason: end_turn`，导致 `run_status.py` 误判 `done` 且 `--smoke` 返回退出码 0；配额耗尽返回 JSON-RPC `error` 时又先被判 `truncated`、超时后被 `timed_out` 覆盖为 `timed-out`。通过确定性检测错误指纹与 `smoke` 精确文本，彻底拦截假完成并准确归因。

## Files

- `skills/agent-roster/scripts/run_status.py`：新增 `failed` 态（优先于 `done` 与 `timed-out`），检测 JSON-RPC `error`、`systemError`、结构化错误 JSON 及 `smoke` 非 `ok` 回复，输出 `error` 字段
- `skills/agent-roster/scripts/delegate.py`：在 `--wait` 轮询终态集合中加入 `failed`
- `skills/agent-roster/scripts/retry_check.py`：在 `FAILED_STATES` 中加入 `failed`
- `skills/agent-roster/references/delegation-contract.md`：第 94 行状态列表补入 `failed`
- `skills/agent-roster/tests/test_scripts_reliability.py`：新增 `RunStatusFailureDetectionTest` 守卫 4 类场景

## Validation

- `python3 -W error -m py_compile` 预检全部改后脚本与测试
- `git apply --check --recount skills/agent-roster/patches/20261215-165700-run-status-failed-and-smoke-check/change.patch`
- `git diff --check -- skills/agent-roster/scripts skills/agent-roster/references skills/agent-roster/tests`
- `python3 -W error -m unittest discover -s skills/agent-roster/tests`
- `make check-names check-style`
