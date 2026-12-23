# Proposal: 合入 v11/v12 节点快捷速查图标与 gzip 压缩载荷

- 目标：同步合并 senv 侧 flow-atlas@v11/v12 新增能力到开源版，随后彻底退役 senv 中的 flow-atlas。
- 范围：canvas_template.html 与 render_flow.py（节点统一快捷角标懒渲染、双 Tab 速查弹窗、gzip-9+Base64 载荷与 --plain 兜底）、validate_flow.py（quickConfigs/quickEnums 校验）、spec-schema.md、SKILL.md、README.md、tests。
