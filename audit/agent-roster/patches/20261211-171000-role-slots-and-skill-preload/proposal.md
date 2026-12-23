# Extend roles.yaml to declarative role slots with model, skills, and flow batch confirmation

- target: skills/agent-roster
- mode: update
- patch: 20261211-171000-role-slots-and-skill-preload
- risk: medium
- status: proposed

## Intent

向后兼容地把 `roles.yaml` 扩展为声明式角色槽位（支持附加 `| model=<id> | skills=<s1,s2>`），由 `resolve_role.py` 解析与回写；并在 `flow.md` 允许在 Track 确认时一次性批量确认全部可用角色默认槽位，减少多 Stage 重复选人，同时完整保留既有门禁不变量与 `gate_lines.txt`。

## Conflict check

none。完全向后兼容既有 `<role-id>: <host>/<kind>` 格式，不修改任何既定门禁句或 `SKILL.md` 体量；与 `taskrail` 的并发摘要/裁决 patch 配套。

## Rationale

多任务并发时，逐 Stage 手工点选模型和口头交代加载 Skill 会拖慢编排；在 `roles.yaml` 声明每个角色的默认 Endpoint、Model 与预加载 Skill，并在 Track 确认阶段批量放行，可将常规编排摩擦降至最低而不削弱安全门禁。

## Files

- `skills/agent-roster/scripts/resolve_role.py`：新增 `load_role_slots` / `format_slot_value` 与 `--model` / `--skills` 参数，解析并输出 `model:` 与 `skills:`
- `skills/agent-roster/references/roles.md`：记录声明式角色槽位扩展语法与 `--write` 用法
- `skills/agent-roster/references/flow.md`：补充「角色默认槽位批量确认」节
- `skills/agent-roster/tests/test_scripts_reliability.py`：新增槽位解析与写入单测
- `skills/agent-roster/tests/test_flow_contract.py`：新增批量槽位确认与 skill 预加载契约断言

## Validation

- `git apply --check --recount skills/agent-roster/patches/20261211-171000-role-slots-and-skill-preload/change.patch`
- `python3 -m unittest discover -s skills/agent-roster/tests -p 'test_*.py'`
- `git diff --check -- skills/agent-roster/scripts/resolve_role.py skills/agent-roster/references/roles.md skills/agent-roster/references/flow.md skills/agent-roster/tests/test_scripts_reliability.py skills/agent-roster/tests/test_flow_contract.py`
