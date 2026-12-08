# Proposal: 精简 way2cr 常驻 description 并压缩 SKILL.md 冗余表述

- **Target**: `skills/way2cr/SKILL.md`
- **Risk**: low（缩短常驻 description 与主文重复措辞，保留全部契约与门禁）

## Problem
`way2cr/SKILL.md` 达 7,690 B 且 `description` 达 210 字，存在重复别名与长散文。

## Changes
1. 将 `description` 从 210 字压缩至 ~136 字（保留全部触发分支、`原 way-to-cr / solo-code-review` 与 `P0~P3`）。
2. 删除正文首句重复别名，紧缩第 1–4 步冗余表述，压至 ~6.7 KB。

## Verification
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `make check-style`
