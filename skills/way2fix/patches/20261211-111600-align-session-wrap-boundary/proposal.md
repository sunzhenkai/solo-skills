# 对齐 session-wrap 聚焦交付边界：排查弯路移交 way2better 与知识/记忆收尾

- target: skills/way2fix
- mode: update
- patch: 20261211-111600-align-session-wrap-boundary
- risk: low
- status: proposed

## Intent

对齐 `session-wrap` 聚焦交付收尾的新边界：将 `way2fix/SKILL.md` 边界节中「session-wrap（绕过明显弯路时可做弯路复盘）」拆清为 `session-wrap` 负责交付收尾、绕弯/防再犯提效交 `way2better` 或工作区知识/记忆收尾流程。

## Conflict check

配套 patch：`skills/session-wrap/patches/20261211-104500-focus-delivery-and-close-blindspots/`、`skills/trouble-grill/patches/20261211-111600-align-session-wrap-boundary/`、`skills/taskrail/patches/20261211-111600-align-session-wrap-boundary/`、`skills/wiki-data/patches/20261211-111600-align-session-wrap-boundary/`。无其他冲突。

## Rationale

`session-wrap` 已移除弯路复盘职责，同步更新 `way2fix` 上下游衔接描述避免误导路由。

## Files

- `skills/way2fix/SKILL.md`：拆分 `session-wrap` 交付收尾与 `way2better`/知识收尾的边界表述。

## Validation

- `git apply --check --recount skills/way2fix/patches/20261211-111600-align-session-wrap-boundary/change.patch`
- `python3 -m unittest discover -s skills/way2fix/tests -p 'test_*.py'`
- `make check-names && make check-style`
