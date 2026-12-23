# test-mr 默认只跑变更包、离线取依赖，并区分「没有结论」

- target: skills/way2cr
- mode: update
- patch: 20261223-135803-test-mr-scope-offline-inconclusive
- risk: medium
- status: proposed

## Intent

- **范围**：传 `--base-ref` 时默认只跑变更的 Go 包，`--scope all` 恢复全量。
- **依赖**：默认只读本机 Go 模块缓存，私有模块名不会发往代理；`--allow-network` 才联网。`go.sum` 未被跟踪时在临时目录补全，被跟踪时保持只读。
- **状态**：超时、缺依赖或基线没有完整结果时返回 `inconclusive`（退出码 2），不再算作 MR 引入的失败。超时会结束整个进程组。

非目标：不改变非 Go 仓库的 `--cmd` 用法，不修改目标仓工作区。

行为变化：带 `--base-ref` 时默认范围由全量改为变更包。变更包之外的回归需要 `--scope all` 才能发现，报告须写明范围。

## Conflict check

none

## Rationale

全量跑测在大仓容易超时，而超时原先会被归为失败，得到错误的审查结论。变更包加离线缓存能在短时间内给出可用结果；拿不到结果时明确写成没有结论。

验效标准：改前在一个真实 Go 服务仓上二十多分钟没有结果 → 改后同一改动冷缓存 46 秒、热缓存 1.9 秒得到 `pass` → 后续审查中 `test-mr` 应在超时前给出结论，且 `inconclusive` 不出现在 findings 里。

## Files

- `skills/way2cr/scripts/reviewctl.py`：`test-mr` 的范围、离线环境、超时与状态判定
- `skills/way2cr/references/mr-mode.md`：第 8 步范围、依赖与状态表
- `skills/way2cr/evals/cases.yaml`：更新 `mr-test-isolated-env`
- `skills/way2cr/tests/`：覆盖范围选择、离线环境、超时、基线不完整与 `go.sum`

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
- 对真实 Go MR 运行 `test-mr`
