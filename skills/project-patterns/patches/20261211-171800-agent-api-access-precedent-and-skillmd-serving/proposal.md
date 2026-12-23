# 补充 agent-api-access 第 4 处先例与 /skill.md 反代打包避坑要点

- target: skills/project-patterns
- mode: update
- patch: 20261211-171800-agent-api-access-precedent-and-skillmd-serving
- risk: low
- status: proposed

## Intent

在 `references/agent-api-access.md` 补充第 4 处匿名化先例（局域网个人工具集，TypeScript/Hono + React/Vite PWA + Caddy）与 `/skill.md` 在 SPA/PWA/TS 打包架构下的 4 处避坑要点，并同步更新 `SKILL.md` 索引先例数（3 处 → 4 处）；不改变 `project-patterns` 契约版本（保持 `1.6.0`）与既有规则边界。

## Conflict check

none（匿名化表述符合公开仓 `make check-names` 门禁，不触碰 `agent-api-ops.md` 契约与 `SKILL.md` 版本号）。

## Rationale

第 4 处独立落地验证了 SPA catch-all、Vite PWA `navigateFallbackDenylist` 与 `tsc` 不复制 `.md` 导致 `/skill.md` 在生产返回 HTML 或缺失的共性盲点，前置写入模式卡可避免同类应用重复踩坑。

## Files

- `skills/project-patterns/SKILL.md`：更新 `agent 数据接入` 索引行先例计数（3 处 → 4 处）
- `skills/project-patterns/references/agent-api-access.md`：在「应用侧 skill 接口」变体补充 SPA/PWA 反代与构建拷贝提醒，先例表新增第 4 行并补充更正记录

## Validation

- `git apply --check --recount skills/project-patterns/patches/20261211-171800-agent-api-access-precedent-and-skillmd-serving/change.patch`
- `python3 -m unittest discover -s skills/project-patterns/tests`
- `make check-names check-style`
