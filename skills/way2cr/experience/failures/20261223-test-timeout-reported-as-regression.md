# 跑测超时被报成新增失败

- Date: 2026-12-23
- Kind: failure
- Skill: way2cr

## Context

Go 仓库 MR，`go.sum` 未被跟踪；agent 沙箱把 `GOMODCACHE` 指到空目录，本机另有完整模块缓存。

## What happened

`test-mr` 默认跑 `./...`，反复下载依赖，二十多分钟没有结果；MR 与基线都超时，却返回 `new_failures`。改用本机缓存离线只跑变更包，冷缓存约 40 秒通过。

排查时曾用 `GONOPROXY=none` 搭配含公共代理的 `GOPROXY`，这会把私有模块名发给公共代理。

## Lesson

没有结果与失败是两种状态。默认只跑变更包、离线读取本机缓存；`GONOPROXY=none` 只能与 `file://…,off` 搭配。已固化为 `inconclusive` 状态与离线默认值。

验效：超时或缺依赖不再出现在失败列表中。
