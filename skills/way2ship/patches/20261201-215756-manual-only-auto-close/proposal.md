# 锁定 way2ship 严格手动触发与自动闭环交付

- target: skills/way2ship
- mode: update
- patch: 20261201-215756-manual-only-auto-close
- risk: high
- status: proposed

## Intent

锁定 `way2ship` 为严格手动触发的端到端自动闭环入口：仅允许用户显式点名 `/way2ship` 进入；显式调用即授予本轮常规闭环一次性执行权，验证通过后跳过「拟执行闭环」二次拍板，自动完成提交、合入或提 MR、扫密钥推送与无风险清理，仅在命中高风险硬闸（未获点名的线上/共享环境发布与数据变更、密钥扫描命中、重叠脏改动/冲突/强推、有风险清理）时停手确认。

## Conflict check

- `way2ship` 显式授权覆盖 `session-wrap` 第一轮只读等待与 `commit-push` 默认分支推送前二次确认，但完整保留 `commit-push` 路径级暂存与 `grepom push` 密钥扫描等技术安全门禁。
- 配套 patch：`skills/way2better/patches/20261201-215757-way2ship-manual-boundary/`（同步收紧 `way2better` 对 `way2ship` 的引用为仅用户显式点名时走 `/way2ship`），并同步根目录 `README.md` 摘要。

## Rationale

原正文存在两处问题：（1）虽设 `disable-model-invocation: true`，但与其他 skill 边界及正文中未强调「仅手动触发、模型与其他 skill 不代触发」；（2）第 2 步仍停留在「拟执行闭环 + 浓缩为一次选择」，导致显式调用 `/way2ship` 后未自动闭环到底。通过正向契约、evals 场景与单测守卫断言可稳定验证。

## Files

- `skills/way2ship/SKILL.md`：更新 frontmatter description、入口分诊「门 1 · 仅手动触发」、自动衔接、第 2 步常规自动闭环与三类高风险硬闸、第 3 步连续自动执行到底与交付汇报四种终态。
- `skills/way2ship/evals/cases.yaml`：替换为覆盖自动闭环、仅显式触发、未点名线上发布硬闸、受保护分支自动提 MR 等待与升级 `taskrail` 的 6 组用例。
- `skills/way2ship/tests/test_way2ship_contract.py`：同步更新契约断言并增加负向守卫断言。

## Validation

- `git apply --check --recount skills/way2ship/patches/20261201-215756-manual-only-auto-close/change.patch`
- `python3 -m unittest discover -s skills/way2ship/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
