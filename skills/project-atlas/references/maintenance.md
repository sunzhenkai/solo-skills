# 增量维护与自愈

## 变更路由

先运行 `status`，再按下表决定阅读范围。一个改动可命中多页，但不按文件机械建页。

| 代码变化 | 复核内容 |
|---|---|
| 状态、分支、补偿、业务规则 | 所属 L2、对应 L1 核心流程；必要时更新主链路与 L0 摘要 |
| 跨领域步骤、业务结果、外部参与者 | 对应 `flows/` 主链路、涉及领域和 L0 业务闭环 |
| 服务依赖、在线/离线边界、消息、故障传播 | 对应 `architecture/` 页面、相关主链路和时序图 |
| 实体归属、读写方、事件、存储、事务、一致性 | 对应 `data/` 页面、核心实体及使用它的主链路 |
| 实验、权限、审计、容灾等全局策略 | 对应 `cross-cutting/` 页面及受影响的主链路 |
| 仅实现重构且外部行为不变 | 核对映射页的语义；确认无内容变化后 `verify` |
| 新模块未进入 Atlas | 按主链路价值并入现有视图或领域页，或增加最小下钻页 |

`stale` 是计算状态，不手写到 frontmatter。`source_digest` 不一致表示需要复核；`missing_sources` 表示映射已失效，先调整路径再复核。`affected_diagrams` 列出过期页面链接的 Archify 图。每轮只处理 `stale_pages` 与当前需求涉及的页面，无需重写整个 Atlas。

## 复核顺序

1. 读取页面全文和当前 `sources`，保留仍成立的人工说明。
2. 沿代码调用链核实主路径、关键分支和失败结果；没有证据的内容标为草稿或删除。
3. 更新当前页，再检查 L0 摘要、相关主链路、交叉链接和 `affected_diagrams` 是否仍成立。图源变化后按 Archify 契约重新 `finalize`；仓库证据的行号或 commit 变化也同步更新。
4. 对本轮页面运行 `verify`，随后运行 `build` 和 `check`。`check` 将断链、跨层缺链、缺失映射、过期页和无效图交付列为错误。

## 与既有知识库/wiki 分工

- 代码变化只更新 Atlas 当前事实。复核中出现的决策背景、备选方案、经验和台账列入交付回执的 wiki 候选主题，经对应确认后交既有知识库摄入，不在 Atlas 页面展开另一份正文。
- 发现 wiki 旧主张与代码不一致时，仍按代码复核并更新 Atlas，在回执中列出需既有知识库复核的主题；本 skill 不直接修改 wiki 历史。
- Atlas Markdown、独立 HTML 与 `_site/` 的本地链接继续指向 Atlas 内资源。wiki 可能位于私有或项目外工作区，不作为静态站点的发布依赖。

## 图与静态文件

- 复杂且需要探索的图使用 `diagrams/` 中的 Archify JSON + HTML；简单静态图和其他资源放 `assets/`。
- 图的标题和正文使用与页面相同的领域术语；图旁写一句阅读重点和对应业务页链接。
- Archify 的 JSON、delivery/finalize 回执和浏览器证据不发布到 `_site/`；`build` 只复制图 HTML。
- 独立静态 HTML 的 `href` / `src` 使用 Atlas 内相对路径。构建时检查目标并改写其中的 `.md` 链接。
- 删除或移动资源后运行 `check`，修复所有引用。保留仍能支持理解的资源。

`_site/` 全部由 `build` 重建，直接编辑只会被下一次构建覆盖。需要改内容时编辑 Markdown、Archify JSON 或 `assets/` 真源。

## 完成门

- `build` 成功，`_site/index.html` 能作为入口离线打开，交互图只发布 HTML。
- `check.ok=true`，`stale_pages=[]`，没有断链、缺失导航或图回执/摘要错误。
- 本轮涉及的复杂逻辑图与文字一致，Archify `finalize` 已通过，静态 HTML 中的 Markdown 链接已生成对应 HTML 跳转。
- 主链路涉及的领域、架构、数据和横切结论相互链接，没有因本次变化留下相互矛盾的解释。
- 未覆盖范围仍标 `draft`，回执明确说明，避免把局部覆盖描述成全量覆盖。

## 合入前与 CI 挂钩

- 在 PR 合入前检查或 CI 重门禁执行：`python3 <atlas-skill>/scripts/atlasctl.py check --root docs/atlas`。
- 门禁语义：退出码 `0` 表示 `check.ok=true` 且无过期页与断链；退出码 `1` 表示存在 `stale_pages`、`missing_sources`、断链或未 `finalize` 图回执，阻断合入直到完成语义复核与 `verify`。
- 未覆盖模块允许保持 `draft` 而不触发阻断；已建页面一旦源码变化即由 `source_digest` 自动标记过期，防止文档随迭代腐化。
