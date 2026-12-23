# Wave 0：修复 agent-roster 五脚本可靠性与边界缺陷

- target: skills/agent-roster
- mode: update
- patch: 20261207-234200-wave0-scripts-reliability-fixes
- risk: high
- status: proposed

## Intent

1. 修复 `probe_endpoints.py --write` 与 `resolve_role.py` 对「探测状态」最新行位置的冲突：在 `probe_endpoints.py` 补齐 `l2 == "skipped"` 分支（`L2 ⏭` 而非 `❌`），在 `resolve_role.py` 改为按时间戳取最新一条非 L3 探测记录（同时间戳靠前优先），同步修正 `references/roles.md` 描述。
2. 修复 `smoke_gate.py` 跨主机子串误放行：改为按 `Endpoint: <host/kind>` 精确匹配目标行。
3. 修复 `retry_check.py` 残留进程匹配恒等于首 marker 的逻辑错误（改为 `all(m in cmdline for m in markers)`），并将 `KIND_CLI_CANDIDATES` 与 `ADAPTER_MARKERS`（含 `qoder`）抽到 `_roster.py` 作为唯一事实源供 `list_assignments.py` 和 `retry_check.py` 共享。
4. 修复 `delegate.py`：写 run 目录前预检 `acpx` 存在、修复 `--` prompt 剥离不误截 Markdown `- `、后台模式通过 `timeout --kill-after=3`（缺 `timeout` 时用 detached Python watchdog）落实 `--timeout`；在 `delegate.py` / `retry_check.py` / `collect_handoff.py` 统一优雅处理缺失或损坏的 `status.json`。
5. 新增 `tests/test_scripts_reliability.py` 覆盖上述所有回归场景。

## Conflict check

- 与现有 `gate_lines.txt`、`test_agent_roster_contract.py`、`test_flow_contract.py`、`test_list_assignments.py`、`resolve_role.py --self-check` 全部兼容。

## Rationale

`probe_endpoints` 置顶新探测、置底 L3 与 `resolve_role` 读末行直接相反会导致已失效 Endpoint 被放行；`smoke_gate` 跨主机子串匹配会绕过 L3 冒烟门禁；`delegate.py` 后台不执行 `--timeout` 违背受控执行不变量。

## Files

- `skills/agent-roster/scripts/_roster.py`：沉淀共享 `KIND_CLI_CANDIDATES`、`ADAPTER_MARKERS`（含 `qoder`）与 `load_run_status`。
- `skills/agent-roster/scripts/probe_endpoints.py`：`status_bullets()` 补 `l2 == "skipped"`。
- `skills/agent-roster/scripts/resolve_role.py`：按时间戳与非 L3 优先取最新探测行。
- `skills/agent-roster/references/roles.md`：同步表述为「最新一条探测记录」。
- `skills/agent-roster/scripts/smoke_gate.py`：精确匹配目标 `Endpoint: <host/kind>`。
- `skills/agent-roster/scripts/retry_check.py`：修复全 marker 匹配、复用 `_roster.py` 并优雅报错缺失 `status.json`。
- `skills/agent-roster/scripts/list_assignments.py`：复用 `_roster.py` 支持 `qoder` 与多候选 CLI 探测。
- `skills/agent-roster/scripts/delegate.py`：`acpx` 预检、修复 `--` 剥离、后台超时查杀与 `status.json` 容错。
- `skills/agent-roster/scripts/collect_handoff.py`：`status.json` 容错。
- `skills/agent-roster/tests/test_scripts_reliability.py`：新增脚本可靠性端到端回归测试。

## Validation

- `git apply --check --recount skills/agent-roster/patches/20261207-234200-wave0-scripts-reliability-fixes/change.patch`
- `git diff --check -- skills/agent-roster/scripts skills/agent-roster/references skills/agent-roster/tests`
- `python3 -m unittest discover -s skills/agent-roster/tests -p 'test_*.py'`
- `python3 skills/agent-roster/scripts/resolve_role.py --self-check`
