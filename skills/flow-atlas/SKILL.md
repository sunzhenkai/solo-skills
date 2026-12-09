---
id: flow-atlas
name: flow-atlas
description: 生成单页全屏交互式流程全景图（HTML+SVG）：自由缩放拖拽、服务虚线边界显隐、全连线转换逻辑、可搜索概念与大白话索引、去重全量折叠配置、嵌套流程与标准伪代码双视图及核心逻辑解读面板。用户要求梳理数据流、架构流或业务链路全景图，制作可交互流程图，将多源文档或代码融合成单页流程图谱，或点名 flow-atlas 时使用。
---

# Flow Atlas

将复杂系统的数据流、架构流或状态流梳理为**单页全屏交互式 HTML 图谱**。数据建模与前端渲染解耦：agent 产出结构化 `flow-spec.json`，由纯标准库 Python 脚本校验并编译为零外部依赖的单文件 HTML。

本 skill 面向单页全景交互图谱（区别于通用多图编排或项目静态文档站）；默认输出到本地文件（`.tmp/<slug>.html` 或用户指定路径），仅在用户明确指定目标时再执行外部发布或入库。

## 执行闭环

### 1. 确立主视角与一手采证

- **锁定主视角**：以主数据流或主状态流作为画布骨架；辅助视角（如召回、排障、审计视角）仅用于补全缺失环节。
- **逐环节源码核实**：
  - 每条连线与配置挂载点都须核对真实源码入口与调用链，区分前置实体规则与下游组装规则，按真实归属连线。
  - 已注释关闭、现网停用或 0 条生效数据的旧逻辑/配置，在文案中显式标注「已停用 / 现网 0 条」，将其与现网活跃主路径区分开。
  - 不同业务枚举共用相同数值码（如两套状态枚举均含 `100`/`101`）时，在对应枚举的 `plain` 字段中显式提醒区分。
  - 无法从本地代码或参考材料核实的细节明确标注「待核实」，以事实为准。
- **按节点类型采证**：
  - **大白话（`plain`）**：所有 `entity`、`config`、`id`、`enum`、`transform` 及核心 `node` 均写 1~3 句大白话，说清「是什么、归谁控、与易混概念的区别」，前端置顶展示。
  - `entity`：读真实 struct / proto / 表定义，记录文件路径或表名，核实字段类型与主键。
  - `config`：收拢到顶层 `configs{}` 去重仓库，通过 `configRef` / `configRefs[]` 引用；写明物理位置（`source`：库表 + id / Mongo 集合 + key / 配置中心 namespace / 词表路径）、`verifiedAt: YYYY-MM-DD` 与**真实全量正文**（`content`，默认折叠并附一键复制）。若无法只读获取或现网为 0 条，在 `note` 与 `content` 如实记录。
  - `process`：梳理输入、3~6 步核心处理与输出；含循环/回调/分支/嵌套时使用结构化缩进 `flow[]`（`depth: 0..3` + `tag`）并附标准中文伪代码（`pseudocode`）；每步挂 `uses[]` 明确标出所用 `entity`/`config`/`enum` 及操作说明（`op` + `note`，点击直达对应 Tab/概念卡）；关键数据形态转换步挂 `sample` 前后对照。
  - `edge`：凡涉转换、映射、过滤或同步的连线，均写清上游到下游的处理步骤与标准伪代码。
  - `concepts`：盘点 `entity`、`config`、`id`、`enum`（含完整取值）、`transform`（含路径与演进原因）。保持单一粒度：独立实体逐一拆分，标量 ID/Key 与索引 Map 分开登记，路径与行号放 `source` 而非 `alias`。
  - `logicExplainers`（复杂系统推荐）：把启动期装配、嵌套回调、跨段 ID 接力、缓存延迟、新旧对照或降级门禁拆成多 Tab 白话解读（`tldr` + 分步卡 + 白板推演 + `foldableConfigs[]` + 误区对照 + 跳转）。

### 2. 编写 `flow-spec.json`

先阅读 [references/spec-schema.md](references/spec-schema.md)（数据结构与伪代码规范）和 [references/ui-principles.md](references/ui-principles.md)（布局密度与交互原则），将采证结果写入 `.tmp/<slug>.spec.json`（或用户指定路径）。

核心建模约束：
- **水平主干脊柱**：核心数据流沿同一水平中轴从左到右单向贯通，配置表、词表、旁路分支放主干上方或下方辅助位；跨阶段共享存储或消息总线收拢为独立枢纽列。
- **阶段导览与层次**：复杂多阶段链路在顶层声明 `spine[]` 顶部阶段进度条（点击聚焦泳道）；关键核心实体标 `milestone: true`（暖橙加粗框）；存在包含关系的环节使用 `container: true` 父容器套子项。
- **服务虚线框**：在 `services[]` 声明服务/模块名、代码仓、职责与成员 `nodes`；省略坐标时自动按成员包络计算。
- **命名与零冲突**：英文标识符统一 `UpperCamelCase`，原代码/表字段记入 `alias`；画布节点只保留规范名称，补充说明写入弹窗；`alias` 仅放真实代码/表别名（`transform` 的 `alias` 仅作摘要展示）。
- **舒朗布局**：叶子节点占画布面积 ≤ 28%、单列 ≤ 5 节点、服务框 ≤ 16 个；列距 ≥ 84~112px、同服务行距 ≥ 32px、跨服务框净距 ≥ 24px；仅对跨阶段/分支/核心转换连线贴画布短标签（≤ 40%），复杂跨列连线用显式 `points` 绕开节点与标题；文字宽度匹配节点宽。

### 3. 校验 → 自修 → 编译

```bash
python3 <skill-dir>/scripts/validate_flow.py .tmp/<slug>.spec.json
python3 <skill-dir>/scripts/render_flow.py .tmp/<slug>.spec.json .tmp/<slug>.html [--plain]
```

- `validate_flow.py` 校验节点重叠、连线穿节点与标签撞标题（ERROR）、服务框重叠与过挤间隙、文字溢框、画布填充率与标签密度、悬空引用（含 `quickEntities`/`quickConfigs`/`quickEnums`/`flow[].uses[]`）、全局符号 0 冲突、`plain` 覆盖、疑似截断/合成配置、跨枚举重号、`flow[]` 缩进与 `pseudocode` 语法噪音。先清零 `ERROR`（退出码 0），再清零高价值规范 `WARN`。
- `render_flow.py` 将 `spec.json` 注入 `assets/canvas_template.html`，生成二次贝塞尔圆角连线、16px 点击热区、服务虚线边界、自动符号链接、大白话块、可折叠配置（含一键复制）、`仅看主线` 模式、上下游步进导航、节点统一快捷图标（默认隐藏、点顶栏「快捷图标」按需懒渲染，支持 `quickEntities[]`/`quickConfigs[]`/`quickEnums[]`；点击快捷图标直接打开融合后的大尺寸详情弹窗并默认落「详情」Tab，与「实体与存储 / 配置 / 枚举」Tab 共用同一大弹窗，点击节点/连线仍保持右下角概述卡）、嵌套步骤 + 伪代码双视图、步骤级「数据样例」及「核心逻辑解读 ✦」弹窗；数据载荷默认经 `gzip -9` + Base64 无损内嵌并在浏览器端用原生 `DecompressionStream('gzip')` 还原（加 `--plain` 可输出明文）。

### 4. 交付、知识导出与验收

1. **脚本退出码**：确认 `validate_flow.py` 与 `render_flow.py` 均以退出码 0 完成（0 ERROR、0 符号冲突），输出 HTML 非空且完整包含全部泳道、服务、节点、连线、概念、配置与逻辑解读 Tab。
2. **可选 Markdown 知识导出**：当用户要求同步归档为 Markdown 文档或知识库（如 Git 仓文档 / Obsidian）时，从同一份 `flow-spec.json` 一键生成 `INDEX.md` + 原子实体页 + 主题综合页：
   ```bash
   python3 <skill-dir>/scripts/export_md.py .tmp/<slug>.spec.json .tmp/<slug>-docs \
     [--prefix <slug>] [--link-style md|wiki]
   ```
3. **增量迭代**：优先修改 `flow-spec.json` 并重新编译；若确需手工调整生成 HTML，新增 DOM 放在内联 `<script>` 之前，或将脚本块置于 `</body>` 前，确保初始化时全部 DOM 节点就绪。
4. **运行时与截图肉眼验收**（交互页面必做）：
   ```bash
   python3 <skill-dir>/scripts/verify_html.py .tmp/<slug>.html
   ```
   脚本自动选用 Playwright 或本机 Chrome/Chromium，检查无页面报错、概念计数非零、顶栏三块不重叠，并输出截图路径。退出码 `0` 通过、`1` 失败（按 `reasons` 修 spec 后重编译）、`2` 未验证（无可用无头浏览器，如实告知用户，不视为通过）。通过后用图像读取工具打开截图肉眼审查，确认主干从左到右清晰贯通、连线标签无压字后再交付。
5. **汇报摘要**：给出输出文件路径及统计摘要（泳道/服务/节点/连线/概念/配置/逻辑 Tab 数量与文件体积）。
