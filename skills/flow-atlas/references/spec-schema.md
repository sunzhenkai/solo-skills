# flow-spec.json 契约

`layout_flow.py`、`validate_flow.py`、`render_flow.py` 与 `build_atlas.py` 共同消费同一份 JSON 文件。

**目录**：[档位模式](#档位模式metamode) · [顶层结构](#顶层结构) · [字段说明](#字段说明)（[configs](#configs去重真实全量配置仓库) / [spine](#spine顶部主干阶段导览推荐) / [lanes](#lanes) / [services](#services虚线边界) / [nodes](#nodes) / [flow & sample](#结构化-flow-与步骤级数据样例sample) / [edges](#edges) / [concepts](#concepts) / [logicExplainers](#logicexplainers顶栏核心逻辑解读-多-tab-白话面板)） · [伪代码规范](#伪代码规范pseudocode-强制标准)

## 档位模式（`meta.mode`）

| 维度 | `standard`（默认，快速出图与评审） | `deep`（详尽梳理 / 归档 Markdown 知识库） |
|---|---|---|
| 源码核实 & 凭据脱敏 | 强约束：真实入口、停用标注、敏感凭据 `<redacted>` | 同左 |
| 骨架与边界 | 完整泳道、服务虚线框、`spine[]`、主干节点与核心转换边 | 同左 |
| 节点 `plain` / 交接 | 核心与里程碑节点配齐 `plain`、`inputs`/`outputs`；简单透传节点可仅写 `plain` 或 `desc` | 全部主线 `process` / `hub` 配齐 |
| `flow[]` / `uses[]` / `sample` | 仅在核心业务逻辑、状态机、分支/循环节点填写 | 全主线 `process` 配齐嵌套 `flow[]` + `uses[]` + 关键 `sample` |
| `pseudocode` | 仅复杂循环/分支/状态机核心节点填写 | 核心处理节点与关键转换边填写 |
| 连线说明 | 带 `label` 或跨服务转换边写 `plain`/`desc`/`flow`；同服务普通直连边可省略 | 涉及转换/过滤/映射的连线配齐 `flow[]` 与 `pseudocode` |
| `concepts` & `configs` | 核心实体/配置/枚举/ID，配置放 `configs{}` 去重 | 全量实体（含关键内存中间对象、`storage[]`/`fields[]`）与全量配置 |
| `logicExplainers` | 0~2 个高价值核心机制 Tab（简单链路可省略） | 完整多 Tab 白话拆解、对比表与误区纠偏 |

> **大系统 `deep` 模式分块装配建议**：当链路跨越多个仓库或泳道时，优先先产出骨架（`meta` / `lanes` / `services` / `configs` / 核心 `concepts`），再按泳道分批生成 `nodes[]`、`edges[]` 与 `logicExplainers[]` 后由脚本合并，避免单次长输出截断或超时。

## 顶层结构

```json
{
  "meta": {
    "title": "订单与支付数据流全景",
    "subtitle": "实体 · 配置 · ID · 状态流一体化视图",
    "mode": "standard",
    "diagramType": "flow",
    "width": 1680,
    "height": 620
  },
  "categories": {
    "entity":    { "label": "实体", "bg": "#dbeafe", "fg": "#1d4ed8" },
    "config":    { "label": "配置", "bg": "#fef3c7", "fg": "#b45309" },
    "id":        { "label": "ID",   "bg": "#e0e7ff", "fg": "#3730a3" },
    "enum":      { "label": "枚举", "bg": "#ccfbf1", "fg": "#0f766e" },
    "transform": { "label": "转换", "bg": "#ffedd5", "fg": "#c2410c" }
  },
  "configs": {
    "order_rules": {
      "title": "order_rules（MySQL app.config_system id=101）",
      "source": "MySQL app.config_system (id=101, key=order_rules)",
      "verifiedAt": "2026-12-08",
      "format": "json",
      "content": "[{\"rule\": \"...\"}]",
      "note": "全量 12 条现网真实配置"
    }
  },
  "spine": [
    { "title": "阶段1 · 订单录入", "sub": "下单校验 → 生成订单", "lane": "lane_order", "bg": "#dbeafe", "fg": "#1d4ed8", "border": "#93c5fd" },
    { "title": "阶段2 · 支付结算", "sub": "扣款 → 入账完成", "lane": "lane_pay", "bg": "#dcfce7", "fg": "#15803d", "border": "#86efac" }
  ],
  "lanes": [ ... ],
  "services": [ ... ],
  "nodes": [ ... ],
  "edges": [ ... ],
  "concepts": [ ... ],
  "logicExplainers": [ ... ]
}
```

- `meta.mode` 可省略（默认 `"standard"`），取值 `"standard"` 或 `"deep"`，`validate_flow.py` 会按该模式调整内容完整度告警。
- `meta.diagramType` 默认 `"flow"`（`layout_flow.py` 在缺失时自动补齐，便于对接通用 1D 流程导入器）。
- `meta.width` / `meta.height` 在使用 `layout_flow.py` 或 `build_atlas.py --auto-layout` 时可省略，由布局引擎自动反算。
- `categories` 可省略（默认即上述 5 类），也可按领域增减自定义分类。
- `configs` 为去重真实全量配置仓库（推荐所有配置集中放这里，由 `nodes[]`、`concepts[]`、`logicExplainers[]` 通过 `configRef` / `configRefs` 引用，单份存储避免重复膨胀 HTML 体积；向后兼容直接写 `code`）。
- `logicExplainers` 可省略；非空时在顶部工具栏「隐藏服务」按钮左侧自动渲染 **`核心逻辑解读 ✦`** 入口与多 Tab 弹窗。

## 字段说明

### `configs{}`（去重真实全量配置仓库）
每个键（如 `"order_rules"`）对应一个对象：

| 字段 | 必填 | 说明 |
|---|---|---|
| `title` | 是 | 可折叠卡片头部展示的标题，如 `"order_rules（MySQL app.config_system id=101）"` |
| `source` | 是 | 精确物理存放位置（库表 + id / Mongo 集合 + key / 配置中心 namespace / 词表文件路径） |
| `verifiedAt` | 推荐 | 实查核对日期（`YYYY-MM-DD`） |
| `format` | 否 | `json` \| `text` \| `yaml` \| `sql`（`json` 会由 `render_flow.py` 自动缩进美化） |
| `content` | 是 | **真实全量配置正文**（保持完整原文，避免截断或合成占位；连接串密码、私钥、Token 等敏感凭据须替换为 `<redacted>` 等占位符，`validate_flow.py` 会拦截明文凭据；若现网为 0 条记录，如实写 `[]` 并在 `note` 说明）。超过 16 行的 JSON 配置前端自动渲染为可折叠树并附字段/值快搜与「仅看命中」；大文本配置支持关键词高亮跳转与全量一键复制 |
| `note` | 否 | 补充说明（如缓存 TTL、生效时机、条目总数或为何现网为空） |

### `spine[]`（顶部主干阶段导览，推荐）
位于画布顶部（`y ≈ 8..40`）的阶段胶囊与箭头串，用于让读者一眼看清整张全景图的左→右宏观阶段，点击任意胶囊可平滑聚焦到对应泳道：

| 字段 | 必填 | 说明 |
|---|---|---|
| `title` | 是 | 阶段主标题（兼容别名 `label`），如 `"❶ 下单侧：购物车→订单创建"` |
| `sub` | 否 | 阶段副标题摘要，如 `"商品校验 → 优惠试算 → 落单锁库存"` |
| `lane` | 否 | 关联的泳道 `id`，点击时自动缩放聚焦该泳道（省略时无聚焦跳转） |
| `x`, `y`, `w`, `h` | 否 | 胶囊坐标与尺寸；省略时若关联 `lane` 则自动对齐泳道水平范围（默认 `y=16, h=48`） |
| `bg`, `fg`, `border` | 否 | 胶囊背景、文字与边框色（省略时自动继承关联泳道配色） |

### `lanes[]`
| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 泳道唯一标识（供聚焦按钮使用） |
| `label` | 是 | 泳道完整标题，如 `"离线数据流"` |
| `shortLabel` | 否 | 聚焦按钮短名，如 `"离线"` |
| `x`, `y`, `w`, `h` | 否（自动布局可省） | 泳道背景框坐标与尺寸；省略后由 `layout_flow.py` / `build_atlas.py --auto-layout` 按泳道顺序与节点包络自动计算 |
| `bg`, `border`, `badgeBg`, `badgeFg` | 否 | 配色，默认蓝灰系 |
| `stageCode`, `subtitle` | 否 | 阶段编号徽标（如 `"阶段1"`）与阶段副标题摘要；提供任一阶段详情字段后，泳道角标自动附加 `i` 图标、顶部 `spine` 胶囊右侧附加 `详情 ↗` 按钮，支持点击展开阶段概述卡与 4-Tab 完整阶段详情弹窗（详情 / 实体与存储 / 配置 / 枚举） |
| `plain`, `inputs`, `outputs`, `source` | 否 | 阶段级大白话职责、阶段输入/输出边界与代码配置入口 |
| `flow[]`, `pseudocode`, `details[]` | 否 | 阶段级处理步骤（支持 `nodeRef` 指向画布节点 `id` 一键直达、以及 `uses[]`/`sample`）、配套中文伪代码与关键约束列表 |

### `services[]`（虚线边界）
| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 服务唯一标识 |
| `name` | 是 | 顶部悬浮标签文字，如 `"order-service"` 或 `"order-service · 计价引擎（pricing-lib）"`。**每个服务框须对应单一真实部署服务/进程，禁止用 `/` 或 `+` 把多个独立服务混在同一框内**；同一服务跨多阶段出现时使用同色系 |
| `tag` | 否 | 副标题，如 `"Go · 下单与状态机"` |
| `lane` | 否 | 所属泳道名（展示于弹窗角标） |
| `repo`, `desc`, `files[]` | 否 | 弹窗展示的代码仓、职责与关键文件 |
| `nodes[]` | 是 | 归属的节点 `id` 列表 |
| `x`, `y`, `w`, `h` | 否 | 省略时自动按 `nodes` 外接矩形 + 内边距计算；若多服务框相邻较紧，可显式指定微调 |
| `stroke`, `fill`, `badgeBg`, `badgeFg` | 否 | 虚线框与标签配色 |

### `nodes[]`
| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 节点唯一标识 |
| `entity` | 是 | 画布主标题（统一 `UpperCamelCase`） |
| `name` | 是 | 中文名称（弹窗副标题） |
| `subtitle` | 否 | 节点底部小胶囊摘要（简洁 6~14 字） |
| `kind` | 是 | `entity` \| `config` \| `process` \| `hub` |
| `lane` | 是 | 所属泳道 `id` 或 `label` |
| `x`, `y`, `w`, `h` | 否（自动布局可省） | 节点坐标与尺寸；省略后由 `layout_flow.py` 按中英文字符宽度与间距自动排布；已显式提供时默认保留（`--force-layout` 全量重排） |
| `col` | 否（逻辑布局） | 泳道内逻辑列序号（整数 `0, 1, 2...`）；省略时自动按泳道内有向边拓扑层级推导 |
| `tier` | 否（逻辑布局） | 纵向分层：`"config"`（主干上方配置位）\| `"main"`（水平主干中轴）\| `"aux"`（主干下方旁路/辅存储）；省略时按 `kind` 自动推断（`config → "config"`，其余默认 `"main"`） |
| `order` | 否（逻辑布局） | 同 `(lane, col, tier)` 内的纵向排序号（整数，默认按声明顺序） |
| `parent` | 否（逻辑布局） | 指向 `container: true` 父容器节点 `id`，自动布局时按子节点包络反算容器尺寸 |
| `container` | 否 | `true` 表示父容器框，渲染在子节点下方 |
| `milestone` | 否 | `true` 表示主链路关键里程碑节点（橙色醒目高亮框），用于强化视觉主轴层级 |
| `mainline` | 否 | `true` 表示属于核心业务主线（供顶栏「仅看主线」一键淡化配置与旁路节点；全图均省略时自动将非 `config` 节点视为主线） |
| `plain` | 推荐（实体/配置必填） | **大白话说明**（1~3 句人话讲清「是什么、归谁控、和易混对象的区别」，不堆砌源码词；置顶渲染于右下角概述卡与弹窗左栏） |
| `source`, `desc`, `inputs`, `outputs` | 否 | 事实源、技术职责说明、上下游流向文本（正文内符号自动转为可点击链接；弹窗左栏将「上下游流向」展示在「处理步骤」之前，便于先看清交接边界再读步骤细节） |
| `configRef` / `configRefs[]` | 否（`config` 推荐） | 指向顶层 `configs{}` 的键名或键名列表，自动渲染为默认折叠、带元信息与一键复制的真实全量配置块 |
| `quickEntities[]` | 否 | 融合详情弹窗「实体与存储」Tab 与右下角概述卡快捷按钮绑定的 `entity` 概念 `id` 列表；省略时 `render_flow.py` 自动从关联 `entity` 概念推导 |
| `quickConfigs[]` | 否 | 融合详情弹窗「配置」Tab 与右下角概述卡快捷按钮绑定的 `configs{}` 键名列表；省略时 `render_flow.py` 自动从 `configRef(s)` 及关联 `config` 概念推导 |
| `quickEnums[]` | 否 | 融合详情弹窗「枚举」Tab 与右下角概述卡快捷按钮绑定的 `enum` 概念 `id` 列表；省略时 `render_flow.py` 自动从关联 `enum` 概念推导。每节点仅 1 个统一角标且**默认隐藏 + 首次点击顶栏 `快捷图标` 时懒渲染**（零初始 SVG 体积与 DOM），点击直接打开与详情融合的大弹窗并默认展示「详情」Tab |
| `flow[]` | 否 | 处理步骤列表；向后兼容纯字符串，**存在循环/回调/分支嵌套时必须用结构化对象**（见下方「结构化 `flow[]` 与步骤数据样例」） |
| `pseudocode` | 否 | 与 `flow[]` 配套的**语言无关标准伪代码**；提供后在弹窗「处理步骤」标题右侧自动显示 **`[ 文本流程 \| 伪代码 ]`** 切换按钮 |
| `details[]`, `code` | 否 | 补充要点、真实 struct / 短代码或内联配置（超过 14 行或 700 字符亦自动折叠） |

### 结构化 `flow[]` 与步骤级数据样例（`sample`）

当步骤存在循环、迭代器遍历、条件分支或需要展示前后数据形态对照时，每项使用对象格式：

- **迭代器即循环**：`Iterator` / `ForEach` 本身就是本层循环头，须写明被遍历的集合对象与单项具体实体名（如 `遍历 []*OrderItem`），循环体缩进一级（`depth + 1`），**不在循环体内重复写「在迭代器回调内」**。
- **函数调用标清入参与返回值**：步骤涉及关键函数或下游调用时，统一写作 `Fn(核心入参...) → 返回对象`，避免只写无参函数名。
- **严禁黑话与无语义编号**：不写「套餐 / 抽屉 / 货架」等自造比喻，不写 `Step1` / `Step4` 等无语义序号。

```json
{
  "depth": 1,
  "tag": "遍历 []OrderItem",
  "text": "按优先级逐条遍历 []OrderItem：调用 MatchPromoRule(OrderItem, ValidRuleMap) → *AppliedPromo，未命中则跳过",
  "uses": [
    { "kind": "entity", "ref": "ent_ValidRuleMap", "op": "读", "note": "O(1) 查可用优惠规则" }
  ],
  "sample": {
    "title": "展开前 vs 展开后数据样例",
    "blocks": [
      {
        "label": "① 展开前 · 上游输入",
        "badge": "输入",
        "tone": "blue",
        "code": "RuleGroupIds = [100, 200]"
      },
      {
        "label": "② 展开后 · 扁平映射表",
        "badge": "展开集合",
        "tone": "ok",
        "code": "RuleMap = {\"R1\": true, \"R2\": true}",
        "note": "展开后用于 O(1) 子集校验"
      }
    ]
  }
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `text` | 是 | 步骤正文（自动符号链接；关键调用写明 `Fn(核心入参...) → 返回对象`） |
| `depth` | 否 | 缩进层级 `0..3`（默认 `0`）：`0`=顶层顺序步骤（编号 `1.` `2.`，相邻 `0` 级间画 `↓`）；`1/2/3`=逐级向右缩进并加蓝/橙/紫左引导竖线与 `└` 连接符，严禁跨级跳层（如 `0 → 2`） |
| `tag` | 否 | 短语义徽标（2~12 字），如 `"遍历 []OrderItem"`、`"分支 true"`、`"子集校验"`、`"转换点"` |
| `uses[]` | 推荐 | 本步骤用到的实体 / 配置 / 枚举关联及使用说明：`[{ "kind": "entity"\|"config"\|"enum", "ref": "<id 或 configKey>", "op": "产出/读/校验/过滤/映射", "note": "一句话说明本步怎么用它（产出/中间对象建议附类型与 1 行值样例）" }]`；其中 `kind="config"` 的 `ref` 必须命中顶层 `configs{}` 键（`validate_flow.py` 默认硬校验，仅旧稿可传 `--allow-concept-config-ref` 放行）；`op` 自动按语义三色渲染：**产出/写/回填/输出 = 绿**、**读/校验/过滤/遍历 = 蓝**、**映射/控/加权/排序 = 橙** |
| `nodeRef` | 否 | 阶段级 `lanes[].flow[]` 可选指向对应画布节点 `id`（须存在于 `nodes[]`），在阶段概述卡与阶段弹窗步骤右侧渲染直达节点按钮 |
| `sample` | 否 | 提供后在步骤右侧显示带文档图标的 **`数据样例`** 按钮，点击就地展开/收起前后对照卡片；`blocks[]` 每项含 `label`、`code`（JSON 自动美化 + 符号可点击）、可选 `badge`、`tone`（`blue`\|`warn`\|`ok`）、`note` |

### `edges[]`
| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 连线唯一标识 |
| `from`, `to` | 是 | 起点与终点节点 `id` |
| `name` | 否 | 连线弹窗标题，如 `"OrderDraft → PaymentIntent 金额校验与映射"` |
| `plain` | 否 | 一句话大白话说明该连线到底完成了什么事 |
| `label` | 否 | 画布上的可点击短标签 |
| `labelPos` | 否 | `[x, y]`，省略时由 `layout_flow.py` 自动搜索无碰撞走廊位（静态渲染默认取折线最长直线段中点） |
| `points` | 否 | `[[x1,y1], [x2,y2], ...]` 折线拐点，自动转二次贝塞尔圆角；省略时 `layout_flow.py` 自动分配列间通道或上下独立走廊避开中间节点，`render_flow.py` 直接按起终点生成正交折线 |
| `color`, `dashed`, `radius` | 否 | 线色（`#64748b` / `#0891b2` / `#ea580c`）、是否虚线、圆角半径（默认 14） |
| `source`, `desc`, `flow[]`, `pseudocode`, `details[]`, `code` | 否 | 点击连线后弹窗展示的转换逻辑、支持缩进/样例的 `flow[]` 及标准伪代码（未填 `pseudocode` 但有 `code` 时亦启用双视图切换） |

### `concepts[]`
| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 概念唯一标识 |
| `cat` | 是 | 对应 `categories` 的 key（如 `entity`/`config`/`id`/`enum`/`transform`） |
| `name` | 是 | 规范名称（同时用于全文符号自动链接）。**按真实数据结构做概念归一化**（Map 叫 `*Map`/`*Index`、集合叫 `*Set`、缓存叫 `*Cache`，禁止把 Map 照搬历史代码命名成 `*Id`） |
| `plain` | 强烈要求（推荐全量填写） | **大白话说明**：用 1~3 句直白业务语言讲透「它是什么、谁决定它、和哪个容易混淆的词不同」，前端在概述卡、弹窗顶部与关联卡置顶渲染并纳入搜索（若概念做了归一化改名，在此注明「代码原变量为 `...`」） |
| `alias` | 否 | 1:1 等价的原代码/表字段别名。**约束**：① 标量 ID/Key 与内存索引 Map、容器与元素对象严禁共用同一概念的 `alias`（避免点击符号错跳）；② 文件路径/行号放 `source` 而非 `alias`；③ 避免在中英混排备注里夹带裸英文泛词；④ `cat="transform"` 的 `alias` 仅作可读摘要展示，不参与全局符号自动链接注册 |
| `source` | 否（`config` 必填） | 文件路径、表名或**配置具体存放位置** |
| `nodes[]` | 是 | 关联的画布节点 `id` 列表（用于高亮定位） |
| `desc` | 是 | 严谨技术语义说明 |
| `configRef` / `configRefs[]` | 否（`config` 推荐） | 引用顶层 `configs{}` 中的真实全量配置键（渲染为默认折叠的可复制配置块，不撑爆关联卡） |
| `code` | 否（`config` 无 `configRef` 时必填） | 实体结构（有 `fields[]` 时默认折叠为「源码定义」）、**真实全量配置正文**或换算公式 |
| `storage[]` | 否（`entity` 推荐） | 实体多级保存位置清单：`[{ "layer": "MySQL", "location": "db.table", "pk": "id", "sync": "同步说明" }, ...]`，渲染为紧凑单行存储条 |
| `fields[]` | 否（`entity` 推荐） | 实体核心业务字段表：`[["字段名", "类型", "一句说明"], ...]`（去除 ORM/JSON tag 噪音，一屏速查） |
| `values` | 否 | 仅 `enum` 使用：`[["取值", "名称", "说明"], ...]`（若不同枚举存在数值重号，务必在 `plain` 显式区分） |
| `fromTo`, `why` | 否 | 仅 `transform` 使用：转换路径与架构演进原因 |

### `logicExplainers[]`（顶栏「核心逻辑解读 ✦」多 Tab 白话面板）

用于集中拆解画布上难以单靠方块讲透的隐形核心机制（离线组合三步、启动期预计算、跨段 ID 接力、嵌套回调、多级缓存、新旧架构对照、降级门禁等）。每个对象渲染为一个 Tab：

```json
{
  "id": "rule-cartesian",
  "tab": "1. 规则组合与子集校验",
  "tldr": "一句话直说核心机制：启动期先将多槽规则组合展开并建倒排索引，请求到达时查索引取出候选组合，再用子集校验筛掉缺少必填部件的组合。",
  "steps": [
    { "badge": "①", "title": "启动期构建倒排索引", "body": "...", "code": "BuildRuleIndex · 启动期", "highlight": false }
  ],
  "demos": [
    {
      "title": "白板实例推演：为什么查倒排后还要做子集校验",
      "pill": "以双槽组合为例",
      "pillTone": "blue",
      "table": {
        "headers": ["环节", "关系", "路径 A（外部渠道）", "路径 B（自有渠道）"],
        "rows": [["规则校验", "差异", "套外层校验与重写", "直接复用内层已校验结果"]]
      },
      "boxes": [
        {
          "title": "场景 A：双槽都命中 → 放行",
          "tone": "ok",
          "body": "请求同时包含两项要求，子集校验通过。",
          "chips": [
            { "text": "SlotA", "state": "hit" },
            { "text": "SlotB", "state": "hit" }
          ],
          "code": "可选代码块或树状图"
        }
      ],
      "foldableConfigs": [
        { "configRef": "order_rules", "open": false }
      ]
    }
  ],
  "myths": [
    { "no": "常见误区：1 个输入对应 1 条规则", "yes": "真实逻辑：多对多", "detail": "一条双槽规则会同时挂入两个槽位键对应的倒排列表中。" }
  ],
  "jumps": [
    { "type": "node", "id": "node_id", "label": "节点 MatchRule" },
    { "type": "concept", "id": "concept_id", "label": "概念 RuleIndex" },
    { "type": "tab", "id": "other_tab_id", "label": "看新旧架构对照 ↗" }
  ]
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | Tab 唯一标识（可被其他 Tab 的 `jumps` 引用） |
| `tab` | 是 | 顶部 Tab 按钮标题（如 `"1. 规则组合与子集校验"`） |
| `tldr` | 是 | 一句话白话总结（顶部靛蓝高亮条，不堆砌源码字段名） |
| `steps[]` | 否 | 2~4 步横向分步卡（`badge`, `title`, `body`, 可选 `code`, `highlight`） |
| `demos[]` | 否 | 白板推演 / 对照区；每个 demo 支持可选 `table`（`headers[]`, `rows[][]`）、可选 `boxes[]`（`title`, `tone: info\|ok\|bad\|warn`, `body`, 可选 `chips[]`, `code`）、可选 `code` 及可选 `foldableConfigs[]`（引用 `configRef` 或内联 `{title, source, content, open}`，自动渲染为默认折叠的全量配置块） |
| `myths[]` | 否 | 误区纠偏对比卡（`no`, `yes`, `detail`） |
| `jumps[]` | 否 | 底部一键定位按钮（`type: node\|concept\|tab`, `id`, `label`；`validate_flow.py` 校验目标存在） |

## 伪代码规范（`pseudocode` 强制标准）

`nodes[].pseudocode` 与 `edges[].pseudocode` 使用**语言无关的标准中文类代码伪代码**描述核心控制流，剥离具体编程语言语法噪音（如 Go `:= range` / `func(...) bool` / 指针 `*T`、`&x`，或 Python `def` / 列表推导等）：

```text
// 注释：// 单行注释    /* 多行注释 */

// 赋值与数组（下标默认从 1 开始，也可显式声明从 0 开始）
x ← 值
x ← x + 1
item ← A[i]
n ← A.length

// 输入 / 输出与逻辑比较（and, or, not · =, ≠, <, ≤, >, ≥）
算法 MatchOrderRules(CandidateList, ValidRuleMap)
输入: CandidateList, ValidRuleMap
输出: MatchedList
    MatchedList ← 空列表

    对于 CandidateList 中每个元素 cand 执行
        如果 cand.Status ≠ Active or not cand.Enabled 则
            继续下一轮
        结束如果

        rule ← ValidRuleMap[cand.GroupKey]
        如果 rule = 空 则
            继续下一轮
        否则如果 rule.RequiredSlots.length = 0 则
            抛出错误 “规则缺少必填槽位”
        否则
            对于 i ← 1 到 rule.Checks.length 执行
                /* 多行注释：逐项执行校验 */
                当 待重试 and 重试次数 ≤ 3 时执行
                    ...
                结束当
            结束对于
        结束如果
    结束对于

    返回 MatchedList
结束算法
```

要点：
- **严格缩进**（统一 4 空格），每个块级结构必须配对结束词（`结束如果` / `结束当` / `结束对于` / `结束算法`）。
- **保留真实概念/实体/配置/字段符号**（如 `ValidRuleMap`、`GroupKey`），以便前端 `linkifyCode()` 自动高亮并支持点击跳转。
- 聚焦**业务判定、循环层次、早退条件与数据流向**，省略无关的错误处理样板、类型转换和语言细节。
