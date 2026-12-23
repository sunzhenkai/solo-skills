# 对齐 session-wrap 聚焦交付边界：坑候选来源改指复盘提效与知识/记忆收尾

- target: skills/wiki-data
- mode: update
- patch: 20261211-111600-align-session-wrap-boundary
- risk: low
- status: proposed

## Intent

对齐 `session-wrap` 剥离复盘后的新边界：将 `wiki-data/references/ingest.md` 中「会话收尾的弯路复盘交来的坑候选」更新为「复盘提效或知识/记忆收尾交来的坑候选」。

## Conflict check

配套 patch：`skills/session-wrap/patches/20261211-104500-focus-delivery-and-close-blindspots/`、`skills/trouble-grill/patches/20261211-111600-align-session-wrap-boundary/`、`skills/way2fix/patches/20261211-111600-align-session-wrap-boundary/`、`skills/taskrail/patches/20261211-111600-align-session-wrap-boundary/`。无其他冲突。

## Rationale

`session-wrap` 已不再负责弯路复盘与知识库写入，保持 `wiki-data` 摄入来源描述准确一致。

## Files

- `skills/wiki-data/references/ingest.md`：更新坑候选来源措辞。

## Validation

- `git apply --check --recount skills/wiki-data/patches/20261211-111600-align-session-wrap-boundary/change.patch`
- `python3 -m unittest discover -s skills/wiki-data/tests -p 'test_*.py'`
- `make check-names && make check-style`
