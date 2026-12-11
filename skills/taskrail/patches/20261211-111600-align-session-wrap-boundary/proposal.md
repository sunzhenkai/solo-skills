# 对齐 session-wrap 聚焦交付边界：close 移交聚焦交付，复盘另走专门流程

- target: skills/taskrail
- mode: update
- patch: 20261211-111600-align-session-wrap-boundary
- risk: low
- status: proposed

## Intent

对齐 `session-wrap` 聚焦交付的新边界：更新 `taskrail/references/close.md` 完成通知移交提示，使 `session-wrap` 仅对应推送、提 MR/PR 与清理 worktree，弯路复盘与提效另指 `way2better` 或工作区知识/记忆收尾流程。

## Conflict check

配套 patch：`skills/session-wrap/patches/20261211-104500-focus-delivery-and-close-blindspots/`、`skills/trouble-grill/patches/20261211-111600-align-session-wrap-boundary/`、`skills/way2fix/patches/20261211-111600-align-session-wrap-boundary/`、`skills/wiki-data/patches/20261211-111600-align-session-wrap-boundary/`。无其他冲突。

## Rationale

`session-wrap` 已移除弯路复盘与写知识库职责，保持 `taskrail close` 移交描述一致。

## Files

- `skills/taskrail/references/close.md`：拆清 `session-wrap` 交付收尾与复盘提效提示。

## Validation

- `git apply --check --recount skills/taskrail/patches/20261211-111600-align-session-wrap-boundary/change.patch`
- `python3 -m unittest discover -s skills/taskrail/tests -p 'test_*.py'`
- `make check-names && make check-style`
