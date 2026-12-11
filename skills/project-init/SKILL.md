---
id: project-init
name: project-init
description: >-
  按约定脚手架初始化新项目，或把已有项目架构对齐到本 skill 的约定（Python API 与前端）。
  用户要求初始化项目、创建项目脚手架、scaffold，或按 project-init 对齐已有项目时使用。
---

# Project Init

面向用户的输出默认使用简体中文。命令、路径、代码、包名与既成术语保持原文。

按约定脚手架**创建**新项目，或把**已有项目**对齐到本 skill 的架构约定。v1 只覆盖 Python API 与前端两栈；栈内按需求在 reference 的分层表里选层。

## 门禁（强制）

**算触发**（白名单，用户须**显式**表达其一）：

- 点名本 skill / `project-init`；
- 明确要**初始化项目**、**创建项目脚手架**、**scaffold 新项目**；
- 明确要把**已有项目 / 已有架构向本 skill 对齐**（如「按 project-init 对齐」「对齐 FastAPI 脚手架」）。

白名单之外（加功能、改 bug、加页面或接口、`git init`、装机、克隆、启停服务等）按普通编码任务处理。过门禁后，还要等用户确认最终方案、并就缺失依赖表态，才创建目录、改依赖、改配置或重写结构。

## 范围

产物是能跑通的空壳与最小工程基建：配置、空布局、健康检查、`.env.example`（只放变量名与无害示例值）、`.gitignore`、README、`scripts/worktree-setup.sh`（兼容 `taskflow` 自举钩子）、按需 `docs/playbooks/` 索引及两级 CI 模板（快门禁 + 重门禁）。业务功能、装机与系统包、部署、commit / push 留给用户或其他流程；跨项目通用的功能/集成模式卡由 `project-patterns` 维护，可在脚手架就绪后按需叠加。扩栈改本 skill 的 reference，一次脚手架会话只用已有约定。

## 模式

| 模式 | 何时 | 行为 |
|------|------|------|
| `init` | 目标目录不存在、为空，或只有 git 占位（如 `README` / `.gitignore` / `.git`） | 方案确认后用官方工具命令创建，再套本 skill 约定 |
| `align` | 目标已有实质源码或依赖清单 | 对照约定出缺口报告，**确认后再改** |

`align` 沿用目录里已有的框架：已有 Django 按 Django 路径对照，已有 Next.js 按 Next.js 路径、已有 Vite 按 Vite 路径对照；Flask、Vue、CRA 等无 reference 的框架先报告不兼容。换框架属于迁移，只在用户明确要求时进入，仍先给计划再改。

一次会话只服务**一个**目标根。前后端都要时，先问清是两个根还是 monorepo 子目录，再分别套对应 reference。

## 栈：默认 + 例外

| 栈 id | 何时 | 先读 |
|-------|------|------|
| `python-api` | 像 API 服务的 Python | [references/python-api.md](references/python-api.md) |
| `frontend` | 像 SPA / 站点 UI 的前端 | [references/frontend.md](references/frontend.md) |

Python 但不是 API（CLI / 库 / 脚本）→ 告知 v1 未覆盖并停下。

**按需求选层（强制）**：分层表（含「建议」列）只在各 reference 里。用户点名的库优先，并在摘要标明偏离；需求没说到的层取默认。

- **python-api 默认**：FastAPI + Pydantic / OpenAPI + SQLAlchemy；asyncio · uvicorn；pytest · httpx；uv，推荐 Ruff 与 mypy / pyright。
  例外：要 Admin / MTV / Django 生态 → Django（特定场景再用，随 Django ORM 与 DRF）；Flask、Litestar、Tortoise 仅用户点名；模型与 schema 一体 → SQLModel；需要后台任务再用 Celery · Dramatiq · ARQ 之一；浏览器 E2E → Playwright。
- **frontend 默认**：Vite 路径——React + TypeScript + Vite；Tailwind CSS + CSS Variables / Design Tokens；shadcn/ui + Radix UI；Lucide React；TanStack Query + Zod；项目级 `DESIGN.md` + 组件与页面模式；Storybook + Playwright + 视觉回归。
  例外：SSR / RSC / SEO / App Router / 全栈路由，或点名 Next.js → **Next.js 路径**（`create-next-app` 承担构建与服务端，其余层不变；一次只走一条，Vite 与 Next 并存不允许）；有表单时加 React Hook Form；需要客户端全局状态再用 Zustand；需要单元测试再用 Vitest；动效用 Motion 按需。

包管理器：用户指定优先；否则 Python `uv`、前端 `pnpm`。缺失时列入依赖缺口并**询问是否补齐**（安装，或改用回退：Python venv + pip，前端 npm）；切换包管理器与全局安装都以用户同意为前提。

## 工作流

1. **过门禁**：判定 `init` 或 `align` 与目标路径（未给则问）。完成：模式与路径已定。
2. **收集输入**：补齐栈、项目名、包管理器及影响选层的需求特征（Admin、后台任务、模型与 schema 一体、E2E、SSR）；`init` 核对目标不覆盖已有工程。
3. **形成最终方案并确认**：只读对应 reference，列出模式、路径、各层选择、官方工具命令、约定与冒烟命令，**等待明确确认**。完成：方案获确认。
4. **检查依赖**：核对所需 CLI（`uv`/`python3`/`pnpm`/`node` 及官方脚手架），缺项**询问是否补齐**或启用回退；lockfile 由工具生成。
5. **执行**：`init` **优先借助官方工具命令**（`uv init`/`django-admin startproject`/`pnpm create vite`/`create-next-app`/`shadcn init`）再补约定；`align` 仅改已确认项、保留业务代码。跑完冒烟即停，不留常驻服务。完成：冒烟全过。
6. **交付摘要**（见下），不自动 commit。

## 安全

- 只写用户指定或确认过的路径（家目录根、系统目录、其他仓库都不在其列）。
- `init` 遇到已有源码：改为 `align` 或停下，保留原文件。
- 只运行该栈官方文档中的 create/init CLI，不执行未审查的远程脚本。
- 真实密钥与 `.env` 值不入库。

## 交付摘要

完成后用简短列表告诉用户：

- 模式（`init` / `align`）与目标路径
- 依赖缺口与回退（无缺口可省略）
- 采用的栈、各层选择与偏离默认说明
- 启动方式、健康检查 URL、build / test 命令、worktree 自举脚本与两级 CI 入口，以及修改文件（align 必列）
- 明确未做项（业务、部署、commit）

## 扩展

新增栈：增加 `references/<stack-id>.md`（写清分层表、官方脚手架命令、目录约定、默认依赖、冒烟命令、align 对照清单），并在上方栈表加一行。无 reference 的栈 = 未支持。同类变体（如 `frontend` 的 Vite / Next.js）优先在原 reference 内加一节。
