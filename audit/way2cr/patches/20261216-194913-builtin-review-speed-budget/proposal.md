# 收紧 builtin 审查效率约束：先列证伪清单、并行批量取证、按优先级收窄核验与慢执行体超时

- target: skills/way2cr
- mode: update
- patch: 20261216-194913-builtin-review-speed-budget
- risk: low
- status: proposed

## Intent

解决一次真实 MR 审查中 builtin 模式耗时过长的问题（大量串行 `git show`/grep 跨仓核验，且后台 `/code-review` 子任务约 2 小时才返回），把有效提速经验写成正文约束：
1. 开审前一次性提取全部 MR 兜底声明与前提假设清单集中证伪，避免边审边反复回查。
2. 证据并行批量取：同一轮并行多条只读 `git show`/`git grep`，一次取完整函数或整份文件；大 diff 先落 patch 一次阅读。
3. 核验范围按优先级收窄：仅 P0/P1 候选追跨仓源码，P3 先以 diff 内证据判断；`No findings.` 仍须完整核验。
4. 复用易长耗时执行体（`/code-review`、外部 CLI）时限定待审文件范围并设超时；超时即改用内置并行直审或少量并行 fork。
5. 按风险选引擎：日常 MR 用 `builtin`，改价/计费/资金/权限等高风险变更再升级多引擎交叉。

## Conflict check

none（与现有第 4 节跨文件核验、第 6 节高信噪比过滤及 `No findings.` 门禁兼容，仅追加效率约束）

## Rationale

- 串行取证与无超时长耗时子任务会把原本数分钟的 diff 审查拖到小时级，且不改变审查结论质量。
- 把效率约束放在 `references/builtin-review.md` 第 7 节，`SKILL.md` 边界与 `mr-mode.md` 第 7 步给指针，避免常驻正文膨胀。

## Files

- `skills/way2cr/references/builtin-review.md`：新增第 7 节「执行效率（速度约束）」，原第 7 节顺延为第 8 节
- `skills/way2cr/SKILL.md`：边界与自进化补一行「审查效率」指针
- `skills/way2cr/references/mr-mode.md`：第 7 步 `builtin` 执行说明补效率约束指针
- `skills/way2cr/tests/test_skill_contract.py`：新增 `test_builtin_review_speed_budget` 文本契约断言
- `skills/way2cr/evals/cases.yaml`：新增 `builtin-review-speed-budget` 案例

## Validation

- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
- `make check-style && make check-names`
- `git diff --check`
