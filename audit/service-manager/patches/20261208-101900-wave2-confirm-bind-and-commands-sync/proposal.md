# Proposal: 统一 service-manager 建文件确认、移除过时 0.0.0.0 默认并补齐 stop/跨平台命令

- **Target**:
  - `skills/service-manager/SKILL.md`
  - `skills/service-manager/references/info-file.md`
  - `skills/service-manager/references/start-conventions.md`
  - `skills/service-manager/references/commands.md`
  - `skills/service-manager/evals/cases.yaml`
- **Risk**: low（文档与评估用例一致性修复，不改动任何锁定门禁句）

## Problem
1. `start-conventions.md:48` 与 `commands.md:42,54` 与 `info-file.md:57`（创建 `.service-manager.md` 前需询问）冲突。
2. `SKILL.md:25`、`commands.md:29,40` 仍残留旧版「默认期望监听 `0.0.0.0`」表述，且 `SKILL.md:25` 漏掉 `stop / restart` 需先读身份匹配规则。
3. `commands.md:49` compose `stop` 漏掉 `-f <compose_file>`；`stop` 缺少无参/`@<profile>` 语义；`md5`/`setsid` 缺少跨平台回退。
4. `evals/cases.yaml` 存在与现行只读摘要/建文件确认冲突的陈旧断言。

## Changes
1. 统一 discover 与写踩坑时的 `.service-manager.md` 创建确认规则，并同步 `evals/cases.yaml`。
2. 清除 `SKILL.md` 与 `commands.md` 中过时的默认 `0.0.0.0` 表述，在 `SKILL.md:25` 补入 `stop / restart`。
3. 补全 `stop` 无参/`@<profile>` 规则、compose `-f <compose_file>` 及跨平台 `md5`/`setsid` 回退说明。

## Verification
- `python3 -m unittest discover -s skills/service-manager/tests -p 'test_*.py'`
- `make check-names && make check-style`
