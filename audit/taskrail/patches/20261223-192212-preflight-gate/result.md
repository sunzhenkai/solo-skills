# Result

- target: skills/taskrail
- mode: update
- patch: 20261223-192212-preflight-gate
- risk: high
- status: applied
- applied-at: 2026-12-23T19:22:12+08:00

## Validation

- `git apply --check --recount -R`: pass
- `git diff --check`: pass
- target tests: `python3 -m pytest skills tests -q` 903 passed、5 skipped；`make check-names`、`make check-style`：pass
- 门禁场景重放：应拦的全部被拦，正常任务放行
- behavior: 未运行（会调用真实模型并产生费用）
- privacy check: pass

## Notes

- `update` / `reopen` 的 JSON 输出新增 `confirmations_reset`；仓外自行实现台账写回的适配器需要读取它，并把对应文档一并写回。
- 同一次调用里激活任务并进入 execute 时，适配器须把 `status: active` 一起传入或先激活。
- 脚本只检查「开工前提」是否填写，内容真伪由执行者按出处负责。
- 仓级配套 `docs/task-flow/README.md`、`tests/test_external_ledger_snapshot.py`、`scripts/e2e_cross_repo.py` 随同修改，不在本 patch 内。
