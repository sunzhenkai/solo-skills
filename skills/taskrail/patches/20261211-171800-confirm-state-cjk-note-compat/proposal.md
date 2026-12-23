# 修复 task_state.py 状态解析正则以兼容中文括号附注

- target: skills/taskrail
- mode: update
- patch: 20261211-171800-confirm-state-cjk-note-compat
- risk: low
- status: proposed

## Intent

修复 `scripts/task_state.py` 中 `intent_confirm_state()` 与 `plan_confirm_state()` 对 `确认状态：` / `状态：` 的状态词提取正则，使其在状态值后紧跟中文全角括号附注（如 `confirmed（2026-12-11 用户回复「确认」）`）时仍准确提取前缀状态词 `confirmed`，而非将整段无空白字符串误判为非法状态；同步补充回归单测。

## Conflict check

none（仍仅接受合法枚举词 `pending`/`confirmed`/`not-required`/`assumed`，不含合法词前缀的非法值继续被门禁拒绝）。

## Rationale

中文书写习惯常在 `confirmed` 后紧跟无空格全角括号说明（`confirmed（...）`），原 `(\S+)` 正则把括号一并吞入导致 `task_state.py update --current-ref execute` 误报阻断；改为 `([A-Za-z0-9_-]+)` 可根治且向后兼容。

## Files

- `skills/taskrail/scripts/task_state.py`：`intent_confirm_state()` 与 `plan_confirm_state()` 的捕获组由 `(\S+)` 改为 `([A-Za-z0-9_-]+)`
- `skills/taskrail/tests/test_task_state.py`：新增 `test_confirm_state_allows_inline_cjk_parenthetical_note` 守卫单测

## Validation

- `git apply --check --recount skills/taskrail/patches/20261211-171800-confirm-state-cjk-note-compat/change.patch`
- `python3 -m unittest discover -s skills/taskrail/tests`
- `make check-names check-style`
