# 修复 smoke_gate 模型误匹配与同 messageId 重复块误判

- target: skills/agent-roster
- mode: update
- patch: 20261224-000700-smoke-gate-and-message-dedup
- risk: low
- status: proposed

## Intent

修复 `agent-roster` 两处确定性脚本缺陷：

1. `scripts/smoke_gate.py`：新增 `model_mentioned_as_target(text, model)`，仅在 Trace 头部 `Model:` 行内做词边界匹配，并在 `trace_hits()` 中替换全文 `model_mentioned()`，防止正文提及禁用/报错模型触发假阳性 `verdict: skip`。
2. `scripts/run_status.py` 与 `scripts/collect_handoff.py`：在 `extract_final_text()` 中按非空 `messageId` 累积文本并跟踪 `usage_update` 边界，跳过同 `messageId` 在 `usage_update` 后完整重放等于已累积文本的 `agent_message_chunk`（不影响正常流式分片累加、跨 `messageId` 或无 `messageId` 事件）；`collect_handoff.final_text()` 直接复用 `load_events` 与 `extract_final_text`。
3. `tests/test_scripts_reliability.py`：补充上述两类回归单元测试。

非目标：不修改 `SKILL.md`、`references/` 与 `gate_lines.txt`，不改变其他状态判定规则。

## Conflict check

none。与既有 `endpoint_mentioned_as_target` 头部精确匹配策略、`run_status.py` 冒烟精确 `ok` 校验及 `collect_handoff.py` 回收逻辑完全一致。

## Rationale

1. 实测 Trace 正文若记录某不可用模型的 400 报错，旧版 `smoke_gate.py` 对全文匹配模型名会误返 `verdict: skip`，导致冒烟门禁失效。
2. 实测 `@agentclientprotocol/claude-agent-acp` 在发出 `agent_message_chunk` 与 `usage_update` 后，可能按同一 `messageId` 重放完整文本块，旧版盲目拼接会将 `"ok"` 拼成 `"okok"` 并误判 `state: failed`。

## Files

- skills/agent-roster/scripts/smoke_gate.py：新增 `model_mentioned_as_target()` 并在 `trace_hits()` 中使用
- skills/agent-roster/scripts/run_status.py：在 `extract_final_text()` 中增加同 `messageId` 跨 `usage_update` 完整重放去重
- skills/agent-roster/scripts/collect_handoff.py：`final_text()` 复用 `run_status.load_events` 与 `run_status.extract_final_text`
- skills/agent-roster/tests/test_scripts_reliability.py：新增 `smoke_gate` 头部模型匹配与 `messageId` 重放去重回归单测

## Validation

- 应用前：`git apply --check --recount audit/agent-roster/patches/20261224-000700-smoke-gate-and-message-dedup/change.patch`
- 应用后：`git diff --check -- skills/agent-roster`、`make test`、`make check-names`、`make check-style`
- 现场回归：实跑目标 Trace 下的 `smoke_gate.py`（预期 `verdict: required`, RC=1）与重放冒烟 run 的 `run_status.py`（预期 `state: done`, `final_text: 2B`）
