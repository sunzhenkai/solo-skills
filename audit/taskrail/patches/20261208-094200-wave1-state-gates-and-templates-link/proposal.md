# Wave 1：修复 task_state.py design 拦截与归档/重开缺口并挂回 templates.md 指针

- target: skills/taskrail
- mode: update
- patch: 20261208-094200-wave1-state-gates-and-templates-link
- risk: high
- status: proposed

## Intent

1. 修复 `scripts/task_state.py`：`has_design_docs()` 排除 `design/grill.md`；`has_approval()` 支持 `TASK.md`/`PLAN.md` 中的 `批准：not-required: <理由>` 豁免（与 `taskflow/scripts/check_handoff.py` 对齐）；子任务 `driver` 支持 `<parent>--<child>-driver`（兼容旧 `<child>-driver`）。
2. 在 `scripts/task_state.py` 补齐 `archive` 与 `reopen` 原子子命令，并修正 `INDEX.md` 归档表优先取 `meta['archived']` 而非 `updated`。
3. 在 `SKILL.md` 补充 `references/templates.md` 一层直链，在 `references/templates.md` 结论表前补 `## 当前结论` 子标题，在 `references/ui-delivery.md` 为「实现防错护栏」补明可选锚点与降级自查。
4. 在 `tests/test_task_state.py` 补全回归测试。

## Conflict check

- 配套 patch：`skills/taskflow/patches/20261208-094300-wave1-subtask-driver-and-bypass/`（协同支持 `<parent>--<child>-driver`）。
- 与 `taskrail` 全部 23 份契约与脚本测试兼容。

## Rationale

`design/grill.md` 与轻量设计文档被无条件要求 `APPROVED.md` 会阻断合法执行；`templates.md` 零入口引用构成方差 bug；缺少 `archive`/`reopen` 子命令迫使 agent 绕过锁手工移动任务目录。

## Files

- `skills/taskrail/scripts/task_state.py`
- `skills/taskrail/SKILL.md`
- `skills/taskrail/references/templates.md`
- `skills/taskrail/references/ui-delivery.md`
- `skills/taskrail/tests/test_task_state.py`

## Validation

- `git apply --check --recount skills/taskrail/patches/20261208-094200-wave1-state-gates-and-templates-link/change.patch`
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
