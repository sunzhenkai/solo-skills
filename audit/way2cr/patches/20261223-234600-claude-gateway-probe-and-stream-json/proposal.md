# 增强 way2cr Claude 自定义网关 /v1/models 探活与大 diff 流式心跳指引

- target: skills/way2cr
- mode: update
- patch: 20261223-234600-claude-gateway-probe-and-stream-json
- risk: low
- status: proposed

## Intent

1. `scripts/reviewctl.py`：当 `~/.claude/settings.json` 配置非官方自定义 `ANTHROPIC_BASE_URL` 时，用 3s 超时只读探测 `/v1/models`，成功时返回 `live_models` 与 `models_source: "gateway+config"`（凭据仅内存中消费，不写入返回与日志），失败静默降级为原 `aliases+config`。
2. `references/external-agents.md`：同步说明自定义网关 `live_models` 探测机制，并在无头模式补充大 diff（>15 文件或 >300 行）优先使用 `--output-format stream-json --verbose` 重定向至 `/tmp/way2cr-<key>-claude.ndjson` 并设硬超时的可观测做法。
3. `tests/test_reviewctl.py` 与 `tests/test_skill_contract.py`：补齐自定义网关探活、超时降级、凭据不泄漏与文档契约回归测试。

非目标：不改变未配置自定义 `ANTHROPIC_BASE_URL` 时的默认行为，不引入第三方 HTTP 依赖。

## Conflict check

无冲突；新增 `/tmp/way2cr-<key>-claude.ndjson` 符合 `test_temp_files_are_scoped_to_one_review` 命名约束，输出风格 0 告警。

## Rationale

本轮异源评审在自定义网关下盲选未开通渠道的模型触发 40s 阻塞与 HTTP 503，且 `--output-format json` 缓冲 14 分钟 0 字节导致无法区分活跃与卡死。

## Files

- skills/way2cr/references/external-agents.md
- skills/way2cr/scripts/reviewctl.py
- skills/way2cr/tests/test_reviewctl.py
- skills/way2cr/tests/test_skill_contract.py

## Validation

- `scripts/make_audit_patch.py` 反向 `git apply --check --recount -R` 通过
- `make test` 全仓 29 组并发测试、`make check-names`、`make check-style`、`git diff --check`
