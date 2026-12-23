# 明确自动化群通知走 OpenAPI/Webhook 而非强推 lark-cli 边界

- target: skills/lark-cli
- mode: update
- patch: 20261211-152800-clarify-bot-notify-boundary
- risk: low
- status: proposed

## Intent

在「不做什么」中补充自动化群通知/机器人发消息优先直调飞书 OpenAPI 或自定义群机器人 Webhook，不强推用户将已有应用绑定到 lark-cli。

## Conflict check

none；与门 1 手动进入和薄路由器定位一致。

## Rationale

避免在纯程序化发消息/通知机器人场景下误把用户引导去绑定 lark-cli。

## Files

- `skills/lark-cli/SKILL.md`

## Validation

- `git apply --check --recount skills/lark-cli/patches/20261211-152800-clarify-bot-notify-boundary/change.patch`
- `git diff --check`
- target tests: `python3 -m unittest discover -s skills/lark-cli/tests`
