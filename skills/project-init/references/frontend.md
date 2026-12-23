# 前端

本 reference 只在栈为 `frontend` 时读取，是前端通用空壳分层与落地的唯一出处。若项目选择 React 模板路线（含 `ui-template.lock.json`），交由 `ui-kit` 的模板 `init` 流程；用户点名 Vue / CRA 等则不要套本文件。

本 reference 有两条路径，**一次只走一条**：

- **Vite 路径（默认）**：无特殊需求时的前端 SPA / 站点。
- **Next.js 路径**：需求明确指向 SSR / RSC / SEO / App Router / 全栈路由，或用户点名 Next.js 时。

两条路径共用同一分层与包管理器约定，只换项目骨架、Build 与服务端承担者。**禁止 Vite 与 Next 并存**（例如在 Next 项目里再塞一份 Vite 配置）。

**工具命令优先**：先跑 `pnpm create vite` / `create-next-app` / `shadcn init` / Storybook init。官方 CLI 可用时不要手写 `package.json`、Vite / Next 或 Tailwind 配置来「等价生成」。CLI 缺失时先按 `SKILL.md` 询问是否补齐。

**目录**：[分层](#分层) · [建议 → init 行为](#建议--init-行为) · [Worktree / Playbook / CI](#worktree-自举playbook-与两级-ci两条路径共用) · [Vite 路径（默认）](#vite-路径默认) · [Next.js 路径](#nextjs-路径)

## 分层

「建议」列决定 init 是否默认装入（见下节）。

| 层 | 选择 | 建议 |
| ---- | ------ | ------ |
| Language | TypeScript | 必选 |
| UI Framework | React | 必选 |
| Build | Vite | 默认（Vite 路径） |
| Build / Framework | Next.js | 特定场景再用（SSR / RSC / SEO / App Router / 全栈路由；承担构建与服务端） |
| CSS | Tailwind CSS + CSS Variables / Design Tokens | 默认 |
| UI | shadcn/ui + Radix UI | 强烈推荐 |
| Icons | Lucide React | 默认 |
| Motion | Motion | 需要动效再用 |
| Server State | TanStack Query | 推荐 |
| Validation | Zod | 推荐 |
| Design Spec | 项目级 `DESIGN.md` + 组件与页面模式 | 强烈推荐 |
| Form | React Hook Form | 需要表单再用 |
| Client State | Zustand | 需要客户端全局状态再用 |
| API Contract | OpenAPI / Zod | 有 OpenAPI spec 再用 |
| Component Docs | Storybook | 推荐 |
| E2E | Playwright | 必选 |
| Visual Regression | Playwright `toHaveScreenshot` | 推荐 |
| Unit | Vitest | 需要单元测试再用 |

## 建议 → init 行为

| 建议 | init | align 缺口 |
|------|------|------------|
| 必选 | 必须具备，缺则不算完成 | 列为应补 |
| 默认 | 未指定替代时采用 | 已用等价替代则记录偏差，不强制改回 |
| 强烈推荐 | 默认装入；用户明确拒绝才省略 | 列为应补（除非用户已拒绝） |
| 推荐 | 默认装入；用户明确拒绝才省略 | 列为建议补，确认后再改 |
| 需要表单再用 | **不预装** | 仅当项目已有表单、或用户要加表单时才提议 |
| 需要客户端全局状态再用 | **不预装** | 仅当已有跨页/跨树客户端状态、或用户要加时才提议 |
| 需要动效再用 | **不预装** | 仅当用户要过渡/手势等动效时才提议 |
| 需要单元测试再用 | **不预装** | 仅当用户要组件/函数单测时才提议 |
| 有 OpenAPI spec 再用 | **无 spec 不装 codegen**；有本地/用户给出的 spec 再用官方 codegen | 有 spec 无契约时列为应补；无 spec 不虚构 |
| 特定场景再用 | **不作为默认**；仅用户点名该场景 | 已采用则按该场景对照，不改回默认 |

Next.js 属于「特定场景再用」：仅当用户明确要 SSR / RSC / SEO / App Router 等、或点名 Next.js 时走下方 **Next.js 路径**（官方 `create-next-app`，TypeScript），再按 shadcn 的 Next 指南接入。不要与 Vite 并存。其余层（TS、React、Tailwind + tokens、shadcn/Radix、Lucide、Query、Zod、DESIGN.md、Storybook、Playwright、视觉回归）仍然适用，Build 改由 Next 承担；具体落地见 Next.js 路径一节。

## Worktree 自举、Playbook 与两级 CI（两条路径共用）

- `scripts/worktree-setup.sh`（可执行，供 `taskflow` 的 `--run-setup` 调用）：运行 `pnpm install --frozen-lockfile`（或已确认的 `npm ci`），复用包管理器全局 store，避免软链源仓 `node_modules` 引起路径解析异常；若存在 `.env.example` 且缺失 `.env.local`，按需提示或初始化占位。
- `docs/playbooks/e2e.md`：记录 `playwright install`、运行 E2E 与 `--update-snapshots` 更新视觉回归基线的步骤，在根 `AGENTS.md` / README 用条件指针按需加载。
- 两级 CI 模板（如 `.github/workflows/ci.yml`，按项目托管平台调整）：
  - **快门禁**（每次 PR / push）：`tsc --noEmit` + lint + `build` + 密钥模式扫描；
  - **重门禁**（合入前 / 手动或发版触发）：`storybook build` + Playwright E2E / 视觉回归（若仓库已建 `docs/atlas`，同时跑 `atlasctl check --root docs/atlas`）。

## Vite 路径（默认）

### 官方入口

包管理器：`pnpm` > `npm`（用户指定优先）。无 `pnpm` 时列入缺失，**询问是否补齐**（安装 `pnpm`，或改用 npm）；未确认不得自行切换。在**最终方案已确认、依赖已检查**的空目标（或仅 git 占位）下：

```bash
pnpm create vite . --template react-ts
# 或：npm create vite@latest . -- --template react-ts
```

若 CLI 拒绝非空目录：先确认里面只有安全占位文件；可用官方文档中的 force 类参数，或在临时空目录生成再移入用户确认过的文件。禁止覆盖已有 `src/`。

然后按 **shadcn/ui 当前 Vite 指南**初始化（会安装 Tailwind、写入 CSS Variables 主题，并写 `components.json`）。优先非交互：

```bash
pnpm dlx shadcn@latest init -d
# 或：npx shadcn@latest init -d
```

`-d` / `--defaults` 以当时 CLI 为准；若标志变更，改用官方文档的非交互等价参数，不要手搓与 shadcn 漂移的 Tailwind 配置。

```bash
pnpm dlx shadcn@latest add button
```

空壳：极简占位（标题 + 一个 shadcn `Button` + 一个 Lucide 图标）即可，不要一次装整套组件。Radix 原语由 shadcn 组件依赖引入，**不要**再单独 `add` 一整套 `@radix-ui/*`。

### 各层落地（Vite 路径）

在 Vite + shadcn 之上按表补齐。包名用当时官方包，不在本文件钉死次版本。

| 层 | 做什么 |
|----|--------|
| Language / UI Framework | `react-ts` 模板；禁止改回 JavaScript |
| Build | 保留 Vite；用户未点名 Next 时不要换成 Next |
| CSS / Tokens | 跟随 `shadcn init` 的 CSS Variables；在 `src/styles/tokens.css`（或 shadcn 主题文件旁）放可扩展的 Design Tokens 骨架（颜色 / 间距 / 圆角语义变量），在入口 CSS `@import`；Tailwind 主题映射到这些变量，业务样式只引用 token，不写散落色值 |
| UI | 跟随 `shadcn init`；`src/components/ui/` 只放 shadcn 生成物（底层为 Radix） |
| Icons | 确认 `lucide-react` 已随 shadcn 安装；占位里用一个图标即可 |
| Motion | **不安装** `motion`，除非用户要动效 |
| Server State | 安装 `@tanstack/react-query`；在根部挂 `QueryClientProvider`（空配置，不写业务 query） |
| Validation | 安装 `zod`；与 API 运行时校验共用 |
| Design Spec | 写项目根 `DESIGN.md`：方向一句话、token 命名约定、组件模式（放 `src/components/`，`ui/` 留给 shadcn）、页面模式（一页一主任务、空/加载/错误态）；后续 UI 路线分派与设计语言交由 `ui-kit`（通用路线的完整色阶与对比度校验留给后续 `pretty-ui`），init 只留可填模板，不虚构品牌色阶 |
| Form | 不安装 `react-hook-form`，除非用户要表单 |
| Client State | 不安装 `zustand`，除非用户要客户端全局状态 |
| API Contract | 有 OpenAPI 文档（本地 `openapi.json` / 用户给出的 spec）时用官方 codegen（如 `openapi-typescript`）生成客户端，Zod 做运行时校验；**没有 spec 时不要虚构一整份 OpenAPI**。建 `src/lib/api/`：`client.ts` 薄封装 + 一个与健康检查对应的 Zod schema 作为合同示例 |
| Component Docs | 按当时官方 Vite + React 指南初始化 Storybook；为占位 `Button`（或 `App`）写一条 CSF 故事即可，不要一次铺满 |
| E2E | 安装 `@playwright/test`，写 `playwright.config.ts` 与一条访问根路径的 smoke spec。init **不**默认下载浏览器二进制；README 写明 `playwright install` 后再跑 E2E |
| Visual Regression | 在 Playwright 中加一条对根路径（或约定 Storybook 静态页）的 `toHaveScreenshot`；基线目录写入 `.gitignore` 的例外约定写进 README（首次本地/`--update-snapshots` 生成）。不引入 Chromatic 等 SaaS，除非用户点名 |
| Unit | 不安装 `vitest`，除非用户要单元测试 |

不要默认再加 React Router、MUI、Ant Design 等。用户点名则加，并在摘要标明偏离。

### 目录约定（Vite 路径）

以 Vite + shadcn 官方结果为底，再加本表目录（不要另造 `features/` 分层，除非用户要求）：

```text
<project-root>/
  package.json
  tsconfig.json
  tsconfig.app.json          # 以 CLI 实际产出为准
  vite.config.ts
  playwright.config.ts
  components.json
  DESIGN.md
  index.html
  README.md
  .gitignore
  .storybook/                # Storybook 配置，以官方 CLI 为准
  e2e/
    smoke.spec.ts
    visual.spec.ts           # toHaveScreenshot
  src/
    main.tsx                 # QueryClientProvider
    App.tsx
    index.css                # @import tokens
    styles/
      tokens.css             # Design Tokens 骨架
    lib/
      utils.ts
      api/
        client.ts
        health.ts            # Zod schema 示例
    components/
      ui/                    # 仅 shadcn
      ui/button.stories.tsx  # 或 stories 约定目录，以 Storybook 为准
```

- 路径别名 `@/` 必须在 tsc 与 Vite 中都有效。
- 业务组件放 `src/components/`（`ui/` 留给 shadcn）。
- 不要提交 `node_modules/`。`.gitignore` 含 `.env`、`.env.local`、Playwright 产物；视觉基线目录按 README 约定跟踪或忽略。

README 写清：`dev`、`build`、Storybook、Playwright（含先 `playwright install` 与更新截图基线）。不要写虚构部署环境。

### 冒烟（Vite 路径，init 必做）

```bash
pnpm build
pnpm exec storybook build
```

无 `pnpm` 且方案已确认改用 npm 时：`npm run build` 与官方 Storybook build 等价命令。失败则修复后再结束。不要后台挂起 `dev` / Storybook，也不要默认跑 Playwright（缺浏览器）。

### align 对照（Vite 路径）

已是 Vite + React + TS 时，按分层表逐项看，确认后再补；已是 Next.js 见下方 Next.js 路径的 align 对照：

| 层 | 期望 |
|----|------|
| Language | TypeScript |
| UI Framework | React |
| Build | Vite（Next 场景则为 Next，不改回 Vite） |
| CSS | Tailwind + CSS Variables / Design Tokens，且与 shadcn 一致 |
| UI | `components.json` + `src/components/ui/`（Radix 经 shadcn） |
| Icons | Lucide React 可用 |
| Motion | 有动效需求才需要 Motion；无则不装 |
| Server State | TanStack Query 已接入根 Provider |
| Validation | Zod 已用于契约或表单 |
| Design Spec | 项目根有 `DESIGN.md`，含组件与页面模式约定 |
| Form | 有表单才需要 React Hook Form；无表单不装 |
| Client State | 有跨树客户端状态才需要 Zustand；无则不装 |
| API Contract | 有 spec 则 codegen 或等价 Zod schema；禁止手写无校验的散落 `fetch` 作为唯一合同 |
| Component Docs | Storybook 可 build，至少一条故事 |
| E2E | Playwright 配置 + 至少一条 smoke |
| Visual Regression | 至少一条 `toHaveScreenshot`（或用户明确拒绝视觉回归） |
| Unit | 用户要单测时才需要 Vitest |
| Worktree 自举与两级 CI | 有 `scripts/worktree-setup.sh`、`docs/playbooks/e2e.md` 与快/重两级 CI 门禁（缺则建议补齐，已有则沿用） |

Vue / CRA / Svelte / 无打包静态页：报告「栈不兼容」，**不改代码**，除非用户明确要求迁移并确认计划。仅缺 shadcn/Tailwind、其余已是 Vite+React+TS 时，确认后按官方 `shadcn init` 补齐。

## Next.js 路径

需求指向 SSR / RSC / SEO / App Router / 全栈路由（Route Handlers、Server Actions），或用户点名 Next.js 时走本路径。仍是 React + TypeScript，仅换骨架与构建；**不要回退成 Vite**，也不要在已有 Vite 项目里另塞 Next。

### 官方入口

包管理器：`pnpm` > `npm`（用户指定优先）。无 `pnpm` 时列入缺失，**询问是否补齐**（安装 `pnpm`，或改用 npm）；未确认不得自行切换。在**最终方案已确认、依赖已检查**的空目标（或仅 git 占位）下：

```bash
pnpm create next-app@latest . --ts --tailwind --app --src-dir --import-alias "@/*" --eslint --use-pnpm
# 或：npx create-next-app@latest . --ts --tailwind --app --src-dir --import-alias "@/*" --eslint --use-npm
```

- 标志以**当时** `create-next-app --help` 为准；上面的组合对应「TypeScript + Tailwind + App Router + `src/` + `@/*` 别名 + ESLint」的推荐默认。若标志改名或语义变化，改用官方文档的等价非交互参数，不要手搓 `next.config`/Tailwind 配置。
- 需要 JavaScript、Pages Router 或非 `src/` 布局时**按用户点名**调整标志（如 `--js`、去 `--app`、去 `--src-dir`），并在摘要标明偏离；默认不偏离。
- CLI 拒绝非空目录时：先确认里面只有安全占位文件（`README` / `.gitignore` / `.git`），再按官方文档处理（临时空目录生成后移入）。禁止覆盖已有 `src/` / `app/`。
- 不要 `--example` 拉取未经审查的远程模板；需要时单独确认来源。

然后按 **shadcn/ui 当前 Next.js 指南**初始化（`create-next-app` 已装 Tailwind，`shadcn init` 只补 `components.json` 与 CSS Variables 主题）。优先非交互：

```bash
pnpm dlx shadcn@latest init -d
# 或：npx shadcn@latest init -d
```

```bash
pnpm dlx shadcn@latest add button
```

`-d` / `--defaults` 以当时 CLI 为准；标志变更时用官方非交互等价参数，不要手搓与 shadcn 漂移的配置。空壳：把一个 Server Component 页面（`app/page.tsx`）换成极简占位（标题 + 一个 shadcn `Button` + 一个 Lucide 图标），不要一次装整套组件。Radix 原语由 shadcn 引入，不要另装整套。

### 各层落地（Next.js 路径）

在 Next + shadcn 之上按表补齐。包名用当时官方包，不在本文件钉死次版本。凡是需要浏览器 API / 客户端交互的层（Query Provider、表单、Motion）都要注意 Server / Client 边界——Provider 与仅客户端的组件用 `"use client"` 标记；Server Component 默认不用 `"use client"`。

| 层 | 做什么 |
|----|--------|
| Language / UI Framework | TypeScript + React；禁止改回 JavaScript |
| Build | 保留 Next（App Router）；用户未点名时不要换成 Vite，也不要并存 |
| Router | 用 App Router（`app/`）；默认 Server Component，按需在文件首行 `"use client"` |
| CSS / Tokens | 跟随 `create-next-app` 的 Tailwind 与 `shadcn init` 的 CSS Variables；`src/styles/tokens.css` 骨架 + 入口 `@import`，规则同 Vite 路径 |
| UI | `src/components/ui/` 只放 shadcn 生成物（底层 Radix） |
| Icons | 确认 `lucide-react`；占位用一个图标 |
| Motion | 不安装，除非用户要动效；动效组件 `"use client"` |
| Server State | 安装 `@tanstack/react-query`；用一个 `"use client"` 的 Provider 组件（如 `src/app/providers.tsx`）在根 `layout.tsx` 中包裹（空配置，不写业务 query） |
| Validation | 安装 `zod`；与 API 运行时校验共用 |
| Design Spec | 项目根 `DESIGN.md`，内容约定同 Vite 路径 |
| Form | 不安装 `react-hook-form`，除非用户要表单；表单组件按需 `"use client"` |
| Client State | 不安装 `zustand`，除非用户要客户端全局状态；store 仅在客户端组件消费 |
| API Contract | 同 Vite：有 spec 才 codegen；`src/lib/api/` 薄封装 + Zod 健康检查示例 |
| Health | 用一个 Route Handler（如 `app/api/health/route.ts`）返回 `{ "status": "ok" }`，schema 与 `src/lib/api/` 的 Zod 对齐；**不要**为此引入数据库依赖 |
| Component Docs | 按当时官方 Next.js 指南初始化 Storybook；一条占位故事即可 |
| E2E | 安装 `@playwright/test`，写 `playwright.config.ts` 与一条访问根路径的 smoke spec。init **不**默认下载浏览器二进制；README 写明 `playwright install` 后再跑 E2E |
| Visual Regression | 一条根路径（或约定页）的 `toHaveScreenshot`；不引入 Chromatic 除非用户点名 |
| Unit | 不安装 `vitest`，除非用户要单元测试 |

不要默认再加 React Router（Next 自带路由）、MUI、Ant Design 等。用户点名则加，并在摘要标明偏离。

### 目录约定（Next.js 路径）

以 `create-next-app --src-dir` + shadcn 官方结果为底，再加本表目录（不要另造 `features/` 分层，除非用户要求）：

```text
<project-root>/
  package.json
  tsconfig.json               # paths 含 "@/*" -> "./src/*"（用 --src-dir 时）
  next.config.ts              # 以 CLI 实际产出为准
  playwright.config.ts
  components.json
  DESIGN.md
  README.md
  .gitignore
  .storybook/
  e2e/
    smoke.spec.ts
    visual.spec.ts
  src/
    app/
      layout.tsx              # 根布局；挂 Providers
      page.tsx                # 极简占位（标题 + Button + Lucide）
      providers.tsx           # "use client"：QueryClientProvider
      api/
        health/
          route.ts            # GET 返回 { "status": "ok" }
    styles/
      tokens.css
    lib/
      utils.ts
      api/
        client.ts
        health.ts             # Zod schema 示例
    components/
      ui/
```

- 路径别名 `@/*` 必须在 tsc 与 Next 中都有效（`create-next-app --import-alias "@/*"` 已配好；`--src-dir` 时指向 `./src/*`）。
- 业务组件放 `src/components/`（`ui/` 留给 shadcn）。
- 不要提交 `node_modules/`、`.next/`。`.gitignore` 含 `.env`、`.env.local`、Playwright 产物、`next-env.d.ts` 按官方模板处理。

README 写清：`dev`、`build`、`start`、Storybook、Playwright（含先 `playwright install` 与更新截图基线）、health URL。不要写虚构部署环境。

### 冒烟（Next.js 路径，init 必做）

```bash
pnpm build
pnpm exec storybook build
```

无 `pnpm` 且方案已确认改用 npm 时：`npm run build` 与官方 Storybook build 等价命令。失败则修复后再结束。不要后台挂起 `dev` / Storybook，也不要默认跑 Playwright（缺浏览器）。

### align 对照（Next.js 路径）

已是 Next.js + React + TS 时，按分层表逐项看，确认后再补：**不要**把 App Router 改回 Pages Router，也不要把 Next 换成 Vite。

| 层 | 期望 |
|----|------|
| Language | TypeScript |
| UI Framework | React |
| Build | Next（App Router；不改回 Vite） |
| Router | App Router（`app/`）；Server / Client 边界清晰（仅必要处 `"use client"`） |
| CSS | Tailwind + CSS Variables / Design Tokens，且与 shadcn 一致 |
| UI | `components.json` + `src/components/ui/`（或 CLI 实际产出的等价位置） |
| Icons | Lucide React 可用 |
| Motion | 有动效需求才需要；无则不装 |
| Server State | TanStack Query 通过 `"use client"` Provider 接入根布局 |
| Validation | Zod 已用于契约或表单 |
| Design Spec | 项目根有 `DESIGN.md` |
| Form | 有表单才需要 React Hook Form；无表单不装 |
| Client State | 有跨树客户端状态才需要 Zustand；无则不装 |
| API Contract | 有 spec 则 codegen 或等价 Zod schema；禁止手写无校验的散落 `fetch` 作为唯一合同 |
| Health | 有 Route Handler 健康检查，或用户明确不要 |
| Component Docs | Storybook 可 build，至少一条故事 |
| E2E | Playwright 配置 + 至少一条 smoke |
| Visual Regression | 至少一条 `toHaveScreenshot`（或用户明确拒绝） |
| Unit | 用户要单测时才需要 Vitest |
| Worktree 自举与两级 CI | 有 `scripts/worktree-setup.sh`、`docs/playbooks/e2e.md` 与快/重两级 CI 门禁（缺则建议补齐，已有则沿用） |

仅缺 shadcn/Tailwind、其余已是 Next+React+TS 时，确认后按官方 `shadcn` Next 指南补齐。用户点名 Pages Router 或 JavaScript：按用户要求对照，并在摘要标明偏离，不要强改。
