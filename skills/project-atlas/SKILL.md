---
id: project-atlas
name: project-atlas
description: 项目 Atlas：把项目架构、业务规则和处理流程维护为可下钻的 Markdown 与 HTML 文档，并按源码映射增量更新、复核过期页面。用户要求建立或更新项目 Atlas、持久化项目知识地图 / 架构 / 业务文档、生成 Atlas 静态站点或复核过期 Atlas 页面时使用。
compatibility: Requires Python 3.9+; Git is optional for recording the reviewed commit. Creating or updating Archify diagrams additionally requires Node.js 18+ and the archify skill.
---

# Project Atlas

在目标项目维护一套人可扫读、可逐层下钻的文档。系统总览、跨领域主链路和多视角页面解释整体，领域三层文档承载细节。Markdown 是可编辑真源，`_site/` 是可浏览的静态 HTML 镜像，源码映射说明每页应跟随哪些代码变化。

边界：一次性项目问答与代码取证走 `project-explore`；决策背景、备选方案、经验、台账和跨项目知识归既有知识库/wiki。本 skill 只维护当前项目代码映射的架构与业务 Atlas，不在页面复制 wiki 的决策历史或经验正文。交互图由 `archify` 生成，Atlas 不复制其 schema 或绘图 CLI。

## 与 project-explore 联动

可借 `project-explore` 取证或接其 `archive / project` 交接；ExplorationBrief 与持久化建议只是调查输入，Atlas 仍须按页面 `sources` 复核语义再 `verify / build / check`。持久化项目入口由 Atlas 按 `init` 确认和首批页面门禁完成。

## 固定结构

```text
<atlas>/
├── index.md                     # L0：系统边界、业务闭环、多视角导航与阅读路径
├── flows/<flow>.md              # L1：跨领域端到端业务链路
├── architecture/<topic>.md      # L1：在线、离线、数据、模型及运行时依赖
├── data/<topic>.md              # L1：数据归属、状态、事件与一致性
├── cross-cutting/<topic>.md     # L1：实验、权限、容灾等横切机制
├── domains/<domain>/index.md    # L1：领域职责、核心规则、主题导航
├── domains/<domain>/<topic>.md  # L2：流程、状态机、组件或规则细节
├── diagrams/<slug>.json         # Archify 图源
├── diagrams/<slug>.html         # Archify 交互图与交付回执
├── assets/                      # 图片、SVG、其他静态资源
├── .atlas.json                  # Atlas 版本与源码根
└── _site/                       # 生成物，只发布页面、图 HTML 和 assets
```

每页只讲一个主题。系统视图按实际复杂度建立，以真实内容形成覆盖；简单项目可以先只有 L0 与领域页。`flows/` 串联各领域但不复制其内部规则，`architecture/`、`data/` 与 `cross-cutting/` 分别回答运行时协作、状态一致性和全局机制。页面职责、frontmatter 与阅读验收见 [references/layout.md](references/layout.md)。

## atlasctl

`<this-skill>` 是本 skill 的安装目录。默认 `<atlas>` 是 `<project>/docs/atlas`：`init` 根据 `--source` 推导，其他命令从项目根运行时读取 `./docs/atlas`。显式 `--root` 可覆盖默认落点；`verify` 只修改指定页面的复核元数据。

```bash
ATLASCTL="python3 <this-skill>/scripts/atlasctl.py"
$ATLASCTL init --source <project>                   # 首次先预览 prompt，获确认后再带 --confirm
$ATLASCTL status --root <atlas>                     # 从项目根运行时可省 --root（默认 docs/atlas）
$ATLASCTL verify --root <atlas> --page <atlas-relative-page> [...]
$ATLASCTL build --root <atlas>
$ATLASCTL check --root <atlas>
```

stdout 为 JSON。退出码：0 成功，1 校验或执行失败，2 等待确认。`init` 首次先不带 `--confirm`，向用户展示 `prompt` 后再按 `confirm_args` 执行；已有 Atlas 直接进入 `status`。

## 建立与渐进扩充

1. 写页前读 [references/layout.md](references/layout.md)；先用 `status` 查现状，无 Atlas 时走 `init` 确认并补首批真实页面（空骨架不算完成）。
2. 读入口与核心配置写 L0（系统边界、业务闭环、阅读路径）；复杂系统优先选一条跨领域主链路写 `flows/`，配合 `architecture/`、`data/`、`cross-cutting/` 及所涉领域 L1/L2，未覆盖保持 `draft`。
3. 为 L1/L2 填源码根相对 `sources`（文件/目录/glob）并写清规则与失败路径；需交互图按 [references/diagrams.md](references/diagrams.md) 调 Archify。
4. 建好 L0↔L1↔L2 与主链路↔领域双向相对链接，图放 `diagrams/`、资源放 `assets/`。
5. 语义复核后依次 `verify`、`build`、`check`。完成：L0 到证据链路可下钻、无断链、图已 `finalize`、站点可打开。

## 代码变动后的自愈

`status` 比较每页记录的 `source_digest` 与当前源码内容，输出 `stale_pages`、`affected_diagrams` 和 `missing_sources`。它不依赖 Git，也能发现未提交变更；`verified_commit` 仅用于追溯。

1. 按 [references/maintenance.md](references/maintenance.md) 路由并重读各过期页 `sources` 与调用链，仅改受影响页、导航与变更路径；更新图源须重跑 Archify `finalize`；内容未变亦须核对后再 `verify`（刷新摘要不能替代语义复核）。
2. 新增代码按需并入主题或建最小页，未覆盖区域保留 `draft`。
3. 重跑 `build` + `check`，以 `stale_pages` 清空与 0 error 收口。
4. 已建 Atlas 的仓库建议把 `atlasctl check --root docs/atlas` 接入合入前检查或 CI 重门禁（退出码 0 放行，1 阻断），把文档防腐化自动化。

## 与既有知识库/wiki 联动

Atlas 维护代码核实的当前系统事实。混合任务先完成 Atlas，再列出需要既有知识库摄入或复核的主题，经对应确认后交既有知识库处理；Atlas 不自动写 wiki，也不复制其正文。页面与 `_site/` 不依赖 wiki 外链，静态站点可独立发布。

## 交付

回执给出 Atlas 根、`_site/index.html`、本轮新增/更新页面与图、过期页清零结果及仍为 `draft` 的范围；有知识上下文需要沉淀或复核时，同时列出 wiki 候选主题。凭据写 `<REDACTED>`；不自动 commit / push，不改业务源码。
