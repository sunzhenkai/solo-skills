# flow-atlas

将复杂系统的数据流、架构流或状态流梳理为**单页全屏交互式 HTML 图谱**的 Agent Skill。数据建模与前端渲染解耦：agent 只需生成结构化 `flow-spec.json`，由纯 Python 3 标准库脚本机械校验并编译为零外部依赖的单文件 HTML。

## 核心特性

- **全屏画布 + 悬浮 HUD**：支持以指针为中心滚轮缩放、拖拽平移、全图适配、顶部阶段导览（`spine`）与按泳道一键聚焦。
- **服务/模块虚线边界**：按真实部署服务/进程自动或显式绘制虚线边界与可点击服务标签（同一服务跨多阶段可用同色系），工具栏支持一键显隐。
- **全连线可点击与圆角路由**：自动生成二次贝塞尔圆角折线与 16px 点击热区，点击连线查看输入/输出、嵌套转换步骤与标准中文伪代码。
- **渐进式阅读与融合 4-Tab 大弹窗**：点击节点/连线/服务/概念先在右下角展示紧凑概述卡（置顶大白话 `plain`）；点击「展开详情 ⤢」或节点右上角统一快捷图标，直接打开大尺寸居中弹窗（默认「详情」双栏 Tab，顶部无缝切换「实体与存储 / 配置 / 枚举」Tab），左栏先展示「上下游流向」再展开嵌套「处理步骤」（附绿/蓝/橙三色 `uses[]` 关联与标准伪代码切换），支持全图符号互跳、`← 返回` 历史栈与「仅看主线」模式。
- **大型配置树形折叠与字段快搜**：顶层 `configs{}` 去重存放真实全量配置，超过 16 行的 JSON 配置自动渲染为可折叠树（单行键摘要 + 字段/值快搜 + 「仅看命中」+ 折叠/全展/原文切换 + 一键全量复制），大文本配置支持关键词高亮跳转；顶栏「核心逻辑解读 ✦」多 Tab 面板集中拆解隐形机制、双路径对比表与常见误区；数据载荷默认 `gzip -9` + Base64 内嵌并由浏览器原生 `DecompressionStream('gzip')` 还原（降体积 ~70%，加 `--plain` 可输出明文）。
- **确定性自动布局与一键流水线**：支持仅声明逻辑拓扑（`lane` / `col` / `tier` / `order`），由 `layout_flow.py` 自动估算中英文节点尺寸、泳道标题净空、服务边界与跨列避障走廊；`build_atlas.py` 单次串联 `layout → validate → render → verify [→ export-md]` 并输出结构化 JSON 报告。
- **双档建模（`standard` / `deep`）**：`meta.mode` 默认 `standard` 聚焦主干与核心机制、快速出图；按需切换 `deep` 补齐全主线步骤、中间实体与多 Tab 深度解读。
- **机械校验与可选 Markdown 导出**：`validate_flow.py` 拦截节点重叠、连线穿节点、服务标撞泳道标、标题压字、悬空引用、符号别名冲突与明文凭据泄露；`export_md.py` 可从同一份 spec 一键导出 `INDEX.md`、原子实体页（含保存位置与字段表）与主题综合页（含节点/连线步骤与 `uses[]` 关联，支持标准 Markdown 相对链接或 `[[wikilink]]`）。
- **跨平台单进程运行时与截图验收**：`verify_html.py` 自动选用 Playwright 或 macOS/Windows/Linux 本机 Chrome/Chromium（优先纯标准库单进程 CDP 同步完成 DOM、HUD 重叠检测与截图），无可用浏览器时如实报「未验证」。

## 安装

使用 [`npx skills`](https://github.com/vercel-labs/skills) 单独安装：

```bash
npx skills add sunzhenkai/solo-skills -s flow-atlas
```

## 目录结构

```text
skills/flow-atlas/
├── SKILL.md                      # Agent 执行闭环与门禁规范
├── README.md                     # 本说明文档
├── references/
│   ├── spec-schema.md            # flow-spec.json 字段契约与中文伪代码规范
│   └── ui-principles.md          # 布局密度、圆角路由与交互设计原则
├── scripts/
│   ├── _geom.py                  # 布局/校验/渲染共享几何与字符宽估算（纯标准库）
│   ├── layout_flow.py            # 逻辑拓扑确定性自动布局与避障走廊路由
│   ├── validate_flow.py          # spec 机械校验器（按 meta.mode 分级，支持 --json）
│   ├── render_flow.py            # spec → 单文件交互 HTML 编译器（支持 --auto-layout）
│   ├── build_atlas.py            # 一键流水线：layout → validate → render → verify [→ export-md]
│   ├── export_md.py              # spec → 通用 Markdown 文档包（INDEX + 实体页 + 综合页）导出器
│   └── verify_html.py            # 跨平台单进程运行时 + 截图验收（Playwright / Chrome CDP）
├── assets/
│   └── canvas_template.html      # 零外部依赖的单页 HTML/CSS/JS 模板
├── examples/
│   ├── order-payment-flow.spec.json          # 完整 deep 模式订单与支付全景示例（显式坐标）
│   └── order-payment-flow.logical.spec.json  # 无坐标 standard 逻辑拓扑示例（自动布局回归）
├── tests/
│   └── test_flow_atlas.py        # 契约与端到端单元测试
└── evals/
    └── cases.yaml                # 声明式评审案例
```

## 快速试用（示例输入 → HTML / Markdown）

校验、编译与导出脚本仅依赖 Python 3 标准库；验收脚本另需一个无头浏览器（`pip install playwright && playwright install chromium`，或本机已装 Chrome/Chromium）：

```bash
# 推荐：一键流水线（无坐标逻辑拓扑 -> 自动布局 -> 校验 -> 编译 -> 浏览器验收）
python3 scripts/build_atlas.py examples/order-payment-flow.logical.spec.json /tmp/order-payment-auto.html \
  --auto-layout --write-layout /tmp/order-payment-auto.layout.json

# 或分步执行既有脚本：
# 1. 校验示例 spec（预期退出码 0，0 ERROR / 0 WARN）
python3 scripts/validate_flow.py examples/order-payment-flow.spec.json

# 2. 编译为单文件交互 HTML（默认 gzip-9 无损压缩内嵌，加 --plain 可输出明文版）
python3 scripts/render_flow.py examples/order-payment-flow.spec.json /tmp/order-payment-flow.html

# 3. 运行时与截图验收（退出码 0 通过 / 1 失败 / 2 未验证）
python3 scripts/verify_html.py /tmp/order-payment-flow.html

# 4. 可选：导出独立可浏览的 Markdown 文档包（默认标准相对链接；Obsidian 可加 --link-style wiki）
python3 scripts/export_md.py examples/order-payment-flow.spec.json /tmp/order-payment-docs
```

## 运行测试

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## License

遵循仓库根目录的 [MIT License](../../LICENSE)。
