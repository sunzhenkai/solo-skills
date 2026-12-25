# solo-skills

sunzhenkai 的第一方 Agent Skills 集合：任务流编排、交付闭环、角色评审、跨 agent 委派、代码/仓库/知识工具链（从 `sunzhenkai/dotfiles` 与 `sunzhenkai/agent-roster` 迁入，独立维护）。

## 包含的 Skills

### 任务编排与委派

| Skill | 用途 |
| --- | --- |
| `taskrail` | **任务轨道（唯一编排入口）**：按证据动态进入、跳过或重入 explore / diagnose / grill / design / approve / decompose 等 references；自动规划切片与 `subtasks/`，按依赖推进并在父任务做集成验收；direct / OpenSpec、human / goal 相互独立；workspace 台账可恢复，统一验证、总结知识并归档 |
| `taskflow` | direct / OpenSpec 两种执行适配器共用 workspace 多仓 git worktree 隔离；OpenSpec 子 change 按依赖滚动展开、逐片提交，driver 归档后仍回 taskrail 验收 |
| `session-wrap` | 会话收尾：先判主线是否完成，未完成时确认继续做完、暂停挂起还是彻底放弃；已完成时核对交付闭环（含推送、提 MR/PR、合入及命中信号时的打 tag/发布/部署）、现场清空与遗留落宿，经确认后执行并给明确放手结论 |
| `way2ship` | 单会话自动闭环交付入口（仅手动点名 `/way2ship`）：按任务性质实施验证（排障走 `way2fix`，其余改动直做）→ 复用 `session-wrap` 核对现场与 `commit-push` 门禁 → 自动完成提交、合入或提 MR、扫密钥推送与无风险清理（仅高风险硬闸停手确认） |
| `agent-roster` | 名册化委派：Endpoint 探测、选人、契约执行、Handoff 回收；flow 模式按 Stage 编排跨 agent 任务（原 agent-roster-flow） |

### 质量、排查与评审

| Skill | 用途 |
| --- | --- |
| `anti-lazy` | 意图对齐与反偷懒闸门：按起手/纠偏/交付三入口核对目标、现场证据与阻塞缺口，拦截漏项与假验证 |
| `way2fix` | 问题修复闭环：以复现和因果证据确认根因，给出或实施最小修复，验证原始场景并检查同类风险 |
| `way2better` | 复利改进引擎：基于一手证据做四维摩擦根因诊断，按 L1–L6 杠杆阶梯输出 ROI 方案并路由落地，定义下次验效标准 |
| `trouble-grill` | 问题排查拷问：以可证伪锚点、假设分级与四道门防失焦，适用多轮或易发散的根因排查 |
| `way2cr` | 多引擎代码审查（内置 / Claude Code / Codex / OCR），支持未提交改动、commit 与 MR / PR |
| `role-review` | 可组合的角色化只读评审（engineer/algo/data/sre/ops/biz/product/design/qa/skill） |

### 项目与仓库工具

| Skill | 用途 |
| --- | --- |
| `project-init` | 按约定脚手架创建或对齐项目 |
| `project-explore` | 项目理解与代码取证（Atlas/wiki 路由、问答、调用链、影响面、持久化交接） |
| `project-atlas` | 项目架构与业务逻辑金字塔地图：Markdown / HTML / 静态资源互链、增量维护与源码变动复核 |
| `project-patterns` | 个人项目的可复用设计模式库：把跨项目验证的方案固化为模式卡（动机 / 参与者 / 落地件 / 边界 / 先例）与通用操作规范（含 `agent-api-ops`），目录清单见其 `SKILL.md` |
| `commit-push` | 分析变更、起草提交说明、commit 并 push |
| `repo-manager` | 仓库生命周期管理 |
| `service-manager` | 项目服务启停 / 状态 / 日志台账 |
| `lark-cli` | 飞书 / Lark CLI 路由 |

### 界面与可视化

| Skill | 用途 |
| --- | --- |
| `ui-kit` | **默认 UI 总入口**：按技术栈分派 pretty-ui 或 React 模板路线，衔接风格包、专项 UI skills、DESIGN.md 与验收 |
| `pretty-ui` | 通用 UI 设计、实现与评审引擎：既有/非 React 项目沿用原技术栈，提供设计方向、设计体系、截图打磨、评审与静态 HTML 阅读页 |
| `visualize` | 内容可视化编排：把文档、方案、对话或数据整理成带出处的视觉简报，交 archify（结构图）或 visual-explainer（讲解页）绘制，再核对事实与画面；下游缺失时降级到 pretty-ui 或 Mermaid |
| `flow-atlas` | 单页全屏交互式流程全景图（HTML+SVG）：自由缩放拖拽、服务虚线边界显隐、全连线转换逻辑、可搜索概念与简述索引、去重全量折叠配置、嵌套流程与标准伪代码双视图及核心逻辑解读面板 |

### 知识与对话

| Skill | 用途 |
| --- | --- |
| `wiki-data` | 本地 Markdown 知识 wiki 维护 |
| `role-chat` | 多视角角色对话陪练 |

### Skill 工具链

| Skill | 用途 |
| --- | --- |
| `agent-docs` | 创建、指导与评审 agent 文档：从零设计 Skill、指导与审阅已有 Skill 正文修改、生成或更新 AGENTS.md / CLAUDE.md |
| `skill-upgrader` | 已有 Skill 的升级与审计流程：可审计 patch 更新（`update`）、升级自进化结构（`self-upgrade`）及经验进化（`evolve`，原 skill-evolver）；正文改写参照 `agent-docs` 准则与审阅 |
| `skills-store` | skill 审计与安装门禁 |

## 安装

### 通用（npx skills）

skill 源在仓库的 `skills/<id>/`；CLI 的发现优先级前缀含 `skills/`，整仓安装即可：

```bash
npx skills add sunzhenkai/solo-skills                                    # 全部
npx skills add sunzhenkai/solo-skills -s commit-push                     # 只装一个
npx skills add sunzhenkai/solo-skills -s taskrail -s taskflow            # 核心双件套（纯后端/通用轻装）
npx skills add sunzhenkai/solo-skills -s ui-kit -s pretty-ui             # UI 依赖组
```

### 依赖组

下表的 skill 用相对链接直接读取另一个 skill 的文件，单独安装会断链，需要一起装。其余 skill 之间只按名称或可选文件锚点互相指向，对方没装时按各自正文降级执行（`taskrail` 与 `role-review` 对 `ui-kit` / `pretty-ui` 已解除强依赖，需要 Web UI 视觉验收/返修时再按需同装）。新增跨 skill 相对链接时在此登记，`tests/test_cross_skill_refs.py` 会核对。

| Skill | 需要同装 | 原因 |
| --- | --- | --- |
| `ui-kit` | `pretty-ui` | 默认 UI 总入口的既有/非 React 通用路线直接读取 pretty-ui |
| `taskrail` | `taskflow` | 核心双件套（原子安装组合）：execute 委托 taskflow，共用 worktree 与多 worker 契约 |
| `taskflow` | `taskrail` | 核心双件套（原子安装组合）：确认协议、完成清单与用户表达以 taskrail 为准 |

### 作为 GitHub 上游源消费

本仓库按标准 `skills/<id>/` 目录结构组织，所有正文均为自包含纯文本（无分发期模板占位符），可直接作为公开 GitHub 上游被各类 skill 管理工具（如 `senv skill` 等支持 GitHub 仓库/子目录源的工具）按单个或整仓拉取与分发。

## 外部依赖

上表的 skill 之间互引（如 `taskrail` 交给 `taskflow`、`taskflow` 委托 `openspec-*`）都已在仓内解决；仍依赖下列**不在本仓库**的 skill / 工具（skill 目标目录同为 `~/.agents/skills`）：

| 外部依赖 | 级别 | 来源 | 被谁依赖 |
| --- | --- | --- | --- |
| `openspec-explore` / `openspec-propose` / `openspec-apply-change` / `openspec-archive-change` | 必选（OpenSpec 路径） | `@fission-ai/openspec` CLI 生成 | taskflow、taskrail、agent-roster（flow 模式） |
| `acpx`（二进制，非 skill） | 必选（委派执行） | https://acpx.sh | agent-roster 的委派执行 |
| `playwright` + `axe-core`（运行时，非 skill） | 可选（Web UI 证据门） | `pip install playwright && playwright install chromium`；交付仓 `npm i -D axe-core` | taskrail 的 Web UI 证据检查（`skills/taskrail/scripts/ui_evidence_check.py`） |
| `grilling` / `grill-with-docs` / `domain-modeling` / `codebase-design` / `diagnosing-bugs` | 可选 | `mattpocock/skills` | taskrail（重大取舍前沿拷问、术语与深模块接缝设计、高难排障可选增强）；agent-roster（flow 模式可选增强）；无台账一次性拷问 |
| `archify` | 可选 | https://github.com/tt-a1i/archify | `project-atlas` 新建或更新交互图；`visualize` 结构图 |
| `visual-explainer` | 可选 | https://github.com/nicobailon/visual-explainer | `visualize` 讲解页（缺项时降级到 `pretty-ui` 或 Mermaid） |
| `ui-templates-skill` | 可选（模板路线） | https://github.com/sunzhenkai/ui-templates-skill | `ui-kit` React 模板路线（按 tag 取用；通用路线不依赖） |

> 必选外部 skill（`openspec-*`）纳入 `make install-deps` / `check-deps`；可选依赖（`mattpocock/skills`、`archify`、`visual-explainer`、`ui-templates-skill`）按需安装。Web UI 交付细则见 `skills/taskrail/references/ui-delivery.md`（不依赖仓外 UI skill）。安装仓外 skill 前走 skills-store 审计流程。

### 一键安装（Makefile）

可通过仓库根的 Makefile 安装或检查外部依赖：

```bash
make install-deps   # 必选外部依赖（openspec-*）+ 结尾 check-deps
make install-matt   # 可选：安装 grilling / grill-with-docs / domain-modeling / codebase-design / diagnosing-bugs
make check-deps     # 检查必选外部依赖（~/.agents/skills），缺项非零退出
make install-acpx   # acpx 缺失提示（需按上游方式手动装）
make check-installed # 检查 ~/.agents/skills 下已安装 skill 的跨 skill 链接，断链非零退出
```

细分 target：`install-openspec` / `install-matt`。`SKILLS_DIR=` 可覆盖 `install-openspec`、`check-deps` 与 `check-installed` 的目录；`install-matt` 经 `npx skills add -g` 装到其全局目录，不受它影响。

若已通过其他环境管理工具生成或安装 `openspec-*` 等外部依赖，可按需只运行 `make check-deps` 核对。

## 说明

- 源布局：`skills/<id>/`（git 真相）。仓库根 `.claude/skills/` 下的软链仅为本仓开发时在 Claude Code 里即时生效，不影响安装路径（安装走 `npx skills` 或 `senv skill` 等支持 GitHub 上游的分发工具）。
- 已下线的 skill 移到 `archive/skills/<id>/`，内容与历史 `patches/` / `evolutions/` 原样保留，不再参与安装与测试；条目与下线原因见 [archive/README.md](archive/README.md)。
- skill 结构按「最小 → 完整」分层：`SKILL.md` + `references/` 是底线，`tests/` `evals/` `examples/` `experience/` 按各 skill 成熟度逐步补齐（现状多数 skill 尚无全套）；规范定义见 AGENTS.md「结构约定」。
- 变更审计（`patches/` / `evolutions/`）在仓库根 `audit/<id>/`，不随 skill 安装。
- task 系列流程与使用说明：[docs/task-flow/README.md](docs/task-flow/README.md)。
- `agent-roster` 的仓级文档（ADR、CONTEXT、README）在 `docs/agent-roster/`，保留自其独立仓的完整 git 历史。
- `lark-cli` 的官方 `lark-*` skill 嵌在 lark-cli 二进制里（`lark-cli skills read` 按需读取），不需要也不应该装进 `~/.agents/skills`。
- License: [MITNC-1.1](LICENSE)。
