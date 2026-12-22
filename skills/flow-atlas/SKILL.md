---
id: flow-atlas
name: flow-atlas
description: 生成单页全屏交互式流程全景图（HTML+SVG）：自由缩放拖拽、服务虚线边界显隐、全连线转换逻辑、可搜索概念与大白话索引、去重全量折叠配置、嵌套流程与标准伪代码双视图及核心逻辑解读面板。用户要求梳理数据流、架构流或业务链路全景图，制作可交互流程图，将多源文档或代码融合成单页流程图谱，或点名 flow-atlas 时使用。
---

# Flow Atlas

将复杂系统的数据流、架构流或状态流梳理为**单页全屏交互式 HTML 图谱**。数据建模、确定性布局与前端渲染解耦：agent 只需产出逻辑拓扑 `flow-spec.json`，由纯 Python 3 标准库脚本自动布局、机械校验并编译为零外部依赖的单文件 HTML。

本 skill 面向单页全景交互图谱（区别于通用多图编排或项目静态文档站）；默认输出到本地文件（`.tmp/<slug>.html` 或用户指定路径），仅在用户明确指定目标时再执行外部发布或入库。

## 档位选择（`meta.mode`）

优先按场景选择输出档位并写入 `meta.mode`，细则对照见 [references/spec-schema.md](references/spec-schema.md)：

- **`standard`（默认，面向日常出图与评审，目标 3~5 分钟）**：完整主干拓扑、泳道/服务边界与核心实体/配置/枚举；核心或里程碑节点配齐 `plain`、`inputs`/`outputs` 与关键 `flow[]`；仅复杂状态机/算法节点写 `pseudocode`；普通同服务直连边写 `plain` 或 `desc` 即可；`logicExplainers` 保留 0~2 个高价值核心机制 Tab。
- **`deep`（用户明确要求详尽、深度梳理或归档 Markdown 知识库时）**：全主线 `process`/`hub` 配齐嵌套 `flow[]`、`uses[]`、`inputs`/`outputs`、`pseudocode` 与关键 `sample`；关键内存中间对象建独立 `entity`（附 `storage[]`/`fields[]`）；复杂系统可按泳道分块采证并脚本拼装，避免单次巨型 JSON 输出超时。

## 执行闭环

### 1. 确立主视角与一手采证

- **锁定主视角**：以主数据流或主状态流作为左→右水平主干；辅助视角（召回、排障、审计）用于补全环节。
- **逐环节源码核实**：
  - 核对真实源码入口、调用链与配置挂载点，区分前置实体规则与下游组装规则。
  - 已停用或现网 0 条生效数据的旧逻辑/配置，显式标注「已停用 / 现网 0 条」；无法从本地材料核实的细节标注「待核实」。
  - 跨枚举共用相同数值码时，在对应枚举的 `plain` 中显式说明区分方式。
  - 凡涉内存索引、缓存或分片查找，写清真实索引键维度与过滤时机（前置裁剪 vs 后置过滤）；批量遍历写清请求级预计算、逐项循环体与单项/总上限。
- **直白表达与概念归一化**：
  - `plain` 与 `flow[]` 直接写真实对象名、配置字段与清晰业务环节名，用直白业务语言讲清「是什么、归谁控、与易混对象的区别」，避免生造比喻与 `Step1`/`二期` 等无语义序号。
  - 概念名按真实数据结构归一化（Map 用 `*Map`/`*Index`、集合用 `*Set`、缓存用 `*Cache`），真实代码变量名记入 `alias` 并在 `plain` 注明原变量名；保持单一粒度与 1:1 别名，文件路径放 `source`。
- **关键对象采证**：
  - `configs{}`：去重收拢至顶层，记录物理位置 `source`、`verifiedAt` 与真实全量 `content`；嵌入前须将连接串密码、私钥、API Token 等凭据替换为 `<redacted>` 占位符。
  - `flow[]` 与 `pseudocode`：迭代器/循环头写明遍历集合与单项实体名，循环体按 `depth: 0..3` 逐级缩进，关键调用标明 `Fn(核心入参...) → 返回对象`；`pseudocode` 采用语言无关标准中文伪代码。

### 2. 编写逻辑拓扑 `flow-spec.json`

先阅读 [references/spec-schema.md](references/spec-schema.md)（字段契约、双档对照与伪代码规范）和 [references/ui-principles.md](references/ui-principles.md)（布局密度、圆角路由与交互原则），写入 `.tmp/<slug>.spec.json`。

核心建模要点：
- **逻辑定位代替手算像素**：默认省略 `lanes[]`/`nodes[]` 的 `x/y/w/h` 与 `edges[]` 的 `points`/`labelPos`，仅声明 `lane`、可选 `col`（逻辑列号，省略时按拓扑自动推导）、`tier`（`config` / `main` / `aux`）、`order` 与 `parent`（父容器 `container: true`），交由 `layout_flow.py` 确定性排布并自动避障路由。确需局部微调时再对单个对象补充显式坐标。
- **单一服务虚线框与阶段详情**：每个 `services[]` 对应单一真实部署服务/进程，跨多阶段出现时使用同色系；主干里程碑节点标 `milestone: true`，复杂多阶段链路配置顶部 `spine[]` 导览条，并可在 `lanes[]` 补充阶段级 `plain`/`inputs`/`outputs`/`flow[]`（支持 `nodeRef`）/`pseudocode` 自动生成可点击阶段详情卡与 4-Tab 弹窗。
- **克制画布信息密度**：仅给跨阶段、分支或核心转换连线贴短标签（≤ 40%）；节点画布只保留规范 `UpperCamelCase` 实体名与简短副标题，补充说明收入弹窗详情。

### 3. 一键布局 → 校验 → 编译 → 验收

优先使用统一流水线单次完成全流程，输出结构化 JSON 报告（含阶段耗时、告警、体积与截图路径）：

```bash
python3 <skill-dir>/scripts/build_atlas.py .tmp/<slug>.spec.json .tmp/<slug>.html \
  --auto-layout --write-layout .tmp/<slug>.layout.spec.json
```

- 常用选项：`--plain`（明文 JSON 载荷，默认 `gzip -9` + Base64 无损内嵌）、`--force-layout`（全量重排坐标）、`--check-modals`（额外抽检主干节点弹窗与首个 `logicExplainers` Tab 的无报错与防横向溢出）、`--skip-verify`（跳过浏览器验收）、`--export-md <dir> [--prefix <slug>] [--link-style md|wiki]`（同步导出 Markdown 知识包）、`--open`（可选在系统浏览器打开）。
- 退出码语义：`0` 全部通过；`1` 校验 `ERROR`、编译失败或运行时验收失败（按 `validation.errors` / `verify.reasons` 修 spec 后重跑）；`2` HTML 已成功渲染但无可用无头浏览器（如实告知用户「未验证」）。
- 独立分步脚本保持完全兼容，可按需单独调用：
  - `layout_flow.py <spec.json> [-o out.json | --in-place] [--force]`
  - `validate_flow.py <spec.json> [--json] [--allow-concept-config-ref]`（校验节点/服务/泳道/标牌碰撞、连线穿节点、明文凭据、符号 0 冲突、`uses[config]` 必须命中顶层 `configs{}` 与按 `meta.mode` 分级的规范项）
  - `render_flow.py <spec.json> <out.html> [--plain] [--auto-layout]`
  - `verify_html.py <out.html> [--engine auto|playwright|chrome] [--chrome-bin PATH] [--check-modals]`（自动适配 Playwright 与 macOS/Windows/Linux 本机 Chrome 单进程 CDP 验收）
  - `export_md.py <spec.json> <out_dir> [--prefix <slug>] [--link-style md|wiki]`

### 4. 视觉复查与交付

1. **截图肉眼复查**（交互页面必做）：当 `verify.status` 为 `passed` 时，用图像读取工具打开 `verify.screenshot`，确认主干左→右贯通、泳道/服务标与边标签无压字后再交付；若为 `unverified`（退出码 `2`），如实向用户说明未完成浏览器验收。
2. **增量迭代**：优先修改逻辑 `flow-spec.json` 或 `--write-layout` 落盘的布局 spec 后重跑 `build_atlas.py`。
3. **汇报摘要**：给出输出 HTML 路径、运行模式（`standard`/`deep`）、统计摘要（泳道/服务/节点/连线/概念/配置/逻辑 Tab 数量与体积）及验收状态。
