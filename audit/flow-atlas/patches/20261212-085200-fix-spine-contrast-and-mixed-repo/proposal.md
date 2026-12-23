# flow-atlas spine 对比度回退与单服务嵌入共享库混框误报修复

- target: skills/flow-atlas
- mode: update
- patch: 20261212-085200-fix-spine-contrast-and-mixed-repo
- risk: low
- status: proposed

## Intent

1. 修复 `scripts/render_flow.py` 中顶部 `spine[]` 胶囊未显式指定 `fg` 时直接继承深色泳道标签白字 `lane.badgeFg`（`#ffffff`）导致浅底白字不可读的对比度缺陷，并同步保护底栏图例圆点色避免白底白点；同时完整保留浅底深字泳道与显式 `spine.fg` 的向后兼容行为。
2. 修复 `scripts/validate_flow.py` 的混框质量告警误报：移除基于 `services[].repo` 含 `+` 的 `has_mixed_repo` 规则，改为仅检查 `services[].name` 是否混写多个部署服务名，避免单服务进程标注嵌入共享库（如 `services/order-service + libs/payment-client`）时被误判为混框。

非目标：不改变既有多服务混框检测强度（`services[].name` 含多服务仍正常告警），不改变既有 spec schema。

## Conflict check

none（纯渲染默认色回退与校验误报收敛，完全向后兼容）。

## Rationale

采用纯标准库 WCAG 2.x 相对亮度对比度算法在渲染期自动挑选可读前景色，零外部依赖且兼顾浅色与深色 `lane.badgeBg` 两类配色方案；混框检测聚焦真实部署边界 `services[].name` 可消除共享库场景噪声告警。

## Files

- `skills/flow-atlas/scripts/render_flow.py`：新增 `_parse_hex_rgb` / `_rel_luminance` / `_contrast_ratio` / `_pick_readable_fg` 并用于 `spine[]` 默认前景色与 `legend_html` 圆点色。
- `skills/flow-atlas/scripts/validate_flow.py`：移除 `has_mixed_repo` 及未使用变量，仅按 `services[].name` 判定混框。
- `skills/flow-atlas/tests/test_flow_atlas.py`：新增 `test_single_service_with_embedded_library_repo_does_not_warn_mixed_services` 与 `test_spine_and_legend_fallback_to_dark_fg_when_lane_badge_fg_is_white`。

## Validation

- `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
- `bash skills/skills-store/scripts/audit-skill.sh skills/flow-atlas`（预期 0 阻断 0 告警）
