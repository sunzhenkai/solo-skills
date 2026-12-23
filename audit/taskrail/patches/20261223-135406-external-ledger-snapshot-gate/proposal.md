# 外部存储后端用快照跑同一套门禁

- target: skills/taskrail
- mode: update
- patch: 20261223-135406-external-ledger-snapshot-gate
- risk: medium
- status: proposed

## Intent

`ledger.md` 新增「外部存储后端」：进入 plan / execute 或置 done 前，把任务导出为同结构快照，跑 `task_state.py` 与 `check_handoff.py`，通过才写回；`SKILL.md`「绑定与恢复」说明安装端追加了存储后端说明时先按它绑定任务。非目标：不在本仓实现任何具体后端。

## Conflict check

配套 patch：taskflow `external-ledger-snapshot-gate`。脚本本身不改，快照根就是合法的 workspace 参数。

## Rationale

状态存在文件以外时，后端更新接口不检查实施确认与 SUMMARY，门禁会被绕过。

## Files

- skills/taskrail/SKILL.md
- skills/taskrail/references/ledger.md
- skills/taskrail/references/handoff.md
- skills/taskrail/evals/behavior.json

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- `tests/test_external_ledger_snapshot.py` 用真实脚本验证放行与拦截；行为评测（claude）：`done-needs-evidence` 通过
