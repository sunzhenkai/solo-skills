---
id: lark-cli
name: lark-cli
description: "飞书 / Lark CLI 路由器：按意图用 `lark-cli skills read` 按需加载官方 lark-* 正文，做消息、日历、文档、多维表格、任务、审批等飞书操作（手动点名使用）。"
disable-model-invocation: true
---

# lark-cli（飞书 CLI 路由器）

面向用户的输出默认使用简体中文。命令名、路径、代码、状态值与既成术语保持原文。

本 skill 是**薄路由器**：只负责选 id、再向 CLI 取正文。官方 skill 嵌在 `lark-cli` 二进制里，与 CLI 版本同步，运行时只经 CLI 读取（不装进 `~/.agents/skills` 或各 agent 的 skills 目录）。

源：[larksuite/cli/skills](https://github.com/larksuite/cli/tree/main/skills)（仅供对照，运行时以 CLI 内嵌为准）。

## 三道门禁（防上下文膨胀）

1. **门 1 · 手动进入**：本 skill 仅手动调用，用户点名本 skill /「飞书 CLI」/ `lark-cli` 时进入。点名后要操作飞书业务（发消息、查日程、改文档、多维表格等）才走门 2；只是问「飞书是什么」时直接回答，不读上游正文。
2. **门 2 · 先路由再读**：对照 [catalog](references/catalog.md) 选定**一个**业务 skill；意图不清时先问，不猜。
3. **门 3 · 按需加载**（用 Shell 跑 CLI 读取正文）：
   - 认证/配置/登录/权限 → 只 `lark-cli skills read lark-shared`
   - 业务操作 → 先 `lark-cli skills read lark-shared`，再 `lark-cli skills read <id>`
   - 一次只加载当前子步骤对应的一个业务 skill（禁止一次读多个业务 skill）；跨业务域复合任务分阶段串行推进——完成当前域查询拿到必要 ID/内容后，再按需读下一阶段业务 skill；上游 `references/` 仅在其正文要求时再 `lark-cli skills read <id>/<path>`
   - 不把上游 skill 全文复制到面向用户的回复或工作区文件中

## 加载上游 skill

```bash
command -v lark-cli || { echo "missing lark-cli; run: npm install -g @larksuite/cli"; exit 1; }

# 路由表过时或 id 不确定时，用内嵌清单核对
lark-cli skills list

# 读某个 skill 的 SKILL.md（默认 stdout 为原始 markdown）
lark-cli skills read lark-shared
lark-cli skills read lark-im

# 列出 / 读取其 references（仅在 SKILL.md 要求时）
lark-cli skills list lark-im
lark-cli skills list lark-im/references
lark-cli skills read lark-im/references/<file>
```

CLI 不存在时停下告知用户并给出安装命令 `npm install -g @larksuite/cli`，经用户明确确认后再执行安装（或由用户自行安装）。**禁止**再跑：

- `npx @larksuite/cli@latest install`（会把 20+ 个 skill 写入 `~/.agents/skills`，所有 agent 都会扫到）
- `npx skills add larksuite/cli -g`（同上）

若本机已有 `~/.agents/skills/lark-*`，视为误装：不要 Read 那些目录；需要时让用户删掉，改走上面的 `skills read`。

## 执行流程

1. 过门 1 并预检 `command -v lark-cli`（缺失时按上节提示用户确认安装）。
2. `lark-cli skills read lark-shared` 并检查配置与登录状态；未配置/未登录则按 `lark-shared` 引导 `config init` / `auth login`（提取链接/二维码给用户），待授权完成并复检登录成功再继续。
3. 对照 [catalog](references/catalog.md)（表与 CLI 不一致时以 `lark-cli skills list` 为准）选定当前阶段目标 skill id，执行 `lark-cli skills read <id>`。
4. 只读操作直接执行；**写操作确认门禁（强制）**：所有对外发送、创建、修改、删除或改权限操作，均先展示目标对象（群/人/文档/表）、操作类型、内容摘要与执行身份（默认 `--as user`，除非上游要求 bot 延续；支持 `--dry-run` 时先预演并附结果），取得用户明确确认后再执行真实写入；批处理或跨对象写操作逐类/逐目标隔离确认。
5. 用 CLI JSON 的 `ok` 或退出码验收，面向用户简短汇报结果对象/链接与后续动作；缺 scope 仅回 `lark-shared` 补权，不换 skill 硬试。

## 不做什么

- 不把上游 skill 拷进本仓库、同步树或 `~/.agents/skills`（避免漂移与各 agent 启动期 description 膨胀）
- 不替代官方 skill 正文；路由表过时时以 `lark-cli skills list` / `skills read` 为准
- 不把 App Secret / token 写入对话或仓库
- 不把 `lark-cli` 强推为自动化通知/群机器人发消息的默认通道：纯程序化群通知优先直调飞书 OpenAPI 或群自定义机器人 Webhook，无需将已有应用绑定到 `lark-cli`
