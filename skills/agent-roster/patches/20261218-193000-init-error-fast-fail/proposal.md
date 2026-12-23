# 识别 ACP 初始化/会话建立 JSON-RPC error 并快失败

- target: skills/agent-roster
- mode: update
- patch: 20261218-193000-init-error-fast-fail
- risk: medium
- status: proposed

## Intent

当 ACP 适配器在 `initialize`（id=0）或 `session/new`（id=1）阶段返回 JSON-RPC `error`（如 `-32000 Authentication required`）但 `acpx` 进程未立即退出时，`run_status.py` 应将其判定为 `init-error`（并暴露具体 `error` 摘要）而非 `running`/`timed-out`，`delegate.py --wait` 应在首轮检测即终止挂起进程组快失败，避免干等完整 `timeout`。非目标：不修改 `retry_check.py` 的 `FAILED_STATES`（`init-error` 属「受派方没起来」，应阻止盲目重试）。

## Conflict check

none（不改动 `SKILL.md` 不变量、不引入第三方依赖、`retry_check.py` 自然对 `init-error` 返回 `retry-blocked` 与契约一致）。

## Rationale

2026-12-18 实测未登录适配器在第 4 条事件即返回 `-32000 Authentication required`，因旧 `classify()` 仅检查 `session_result is None` 而未区分 `error` 与 `result`，导致 `pid_alive=True` 时落入 `running` 并空等 6 分钟至 `timed-out` 掩盖真因。本改动纯标准库、仅增一条确定性指纹并配两条单测，零误杀正常会话。

## Files

- `skills/agent-roster/scripts/run_status.py`：提取 `initialize`/`session/new` 的 JSON-RPC `error`，新增 `init-error` 状态与 `error` 输出字段。
- `skills/agent-roster/scripts/delegate.py`：`--wait` 循环识别 `init-error` 后立即退出并终止挂起进程组。
- `skills/agent-roster/tests/test_scripts_reliability.py`：新增 `init-error` 分类与 `--wait` 快失败终止进程组两条单测。

## Validation

- 应用前：`git apply --check --recount skills/agent-roster/patches/20261218-193000-init-error-fast-fail/change.patch`
- 应用后：`git diff --check -- skills/agent-roster/scripts skills/agent-roster/tests`、`python3 -m unittest discover -s skills/agent-roster/tests -v`、`make check-names check-style`
