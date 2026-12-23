# 入口门接受外部后端导出的快照根

- target: skills/taskflow
- mode: update
- patch: 20261223-135406-external-ledger-snapshot-gate
- risk: medium
- status: proposed

## Intent

说明台账在外部后端时 `check_handoff.py` 的 `<workspace>` 传快照根，driver 与 change 仍建在真实 workspace；新增 3 条行为案例。

## Conflict check

配套 patch：taskrail `external-ledger-snapshot-gate`。

## Rationale

否则外部台账的任务没有可用的 OpenSpec 入口门。

## Files

- skills/taskflow/SKILL.md
- skills/taskflow/evals/behavior.json

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- 行为评测（claude）：3 条案例通过
