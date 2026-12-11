# 对齐 session-wrap 聚焦交付边界：排查弯路移交 way2better 与知识/记忆收尾

- target: skills/trouble-grill
- mode: update
- patch: 20261211-111600-align-session-wrap-boundary
- risk: low
- status: proposed

## Intent

对齐 `session-wrap` 剥离复盘与知识库写入后的新边界：将 `trouble-grill` 排查绕弯后的复盘衔接从 `session-wrap`「弯路复盘」调整为 `way2better` 或工作区专门的知识/记忆收尾流程，并同步更新契约测试。

## Conflict check

配套 patch：`skills/session-wrap/patches/20261211-104500-focus-delivery-and-close-blindspots/`、`skills/way2fix/patches/20261211-111600-align-session-wrap-boundary/`、`skills/taskrail/patches/20261211-111600-align-session-wrap-boundary/`、`skills/wiki-data/patches/20261211-111600-align-session-wrap-boundary/`。无其他冲突。

## Rationale

`session-wrap` 已聚焦把事情做完并移除 `detour-review.md`，兄弟 skill 若继续指引交 `session-wrap` 做弯路复盘会造成边界漂移。

## Files

- `skills/trouble-grill/SKILL.md`：更新落盘节衔接措辞。
- `skills/trouble-grill/references/persistence.md`：更新「知识库归档与复盘提效」衔接指向 `way2better` 与知识/记忆收尾流程。
- `skills/trouble-grill/tests/test_trouble_grill_contract.py`：同步更新衔接契约测试断言。

## Validation

- `git apply --check --recount skills/trouble-grill/patches/20261211-111600-align-session-wrap-boundary/change.patch`
- `python3 -m unittest discover -s skills/trouble-grill/tests -p 'test_*.py'`
- `make check-names && make check-style`
