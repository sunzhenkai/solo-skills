# MR 审查过期复查、精简评论与可回读的发布命令

- target: skills/way2cr
- mode: update
- patch: 20261223-135802-mr-freshness-and-verified-publish
- risk: medium
- status: proposed

## Intent

保证发到 MR 的评论对应当前版本、内容合适、确实写入：

1. **过期复查**：`prepare-mr --meta-out` 记录 `reviewed_sha`；`check-mr` 返回 `fresh` / `stale` / `merged` / `closed`，并给出增量范围、需重核条目与新讨论数。
2. **精简评论**：`render --format comment` 只保留位置、问题、证据与建议；`prefs set --deny` 维护本机禁用词，正文命中即报错。
3. **统一发布**：`publish --target mr|commit|inline` 默认只预览，`--yes` 才写入，写入后逐条回读。版本过期、缺证据、MR 已关闭（未加 `--allow-closed`）或行内没有可挂条目时返回 `blocked`。

非目标：不自动发布，不改变评论确认门，不解决或回复既有线程。

## Conflict check

none

## Rationale

审查耗时较长时，MR 可能已有新提交或已合并，旧结论直接发出会误导作者。手工拼 API 请求还容易发错位置，也无法确认是否写入。这三项都属于同一条「报告到评论」链路，共用 `reviewed_sha`，拆开后中间状态不可用，因此放在一个 patch。

禁用词只存本机 `prefs.json`，不写进仓库。

验效标准：改前没有版本核对，发布靠手工命令 → 改后过期时 `publish` 拒绝写入，成功时 `posted[].verified` 为 `true` → 后续发布中，不应再出现评论针对旧版本或需要撤回重发。

## Files

- `skills/way2cr/scripts/reviewctl.py`：`check-mr`、`publish`、`prepare-mr --meta-out`、精简评论与禁用词
- `skills/way2cr/SKILL.md`：第 4 步改为分级、复查、总结、落盘、发布的固定顺序
- `skills/way2cr/references/mr-mode.md`：第 9 步过期复查、第 10 步发布
- `skills/way2cr/references/builtin-review.md`：第 8 节衔接说明
- `skills/way2cr/evals/cases.yaml`：新增 `mr-freshness-before-report-and-publish`，更新 `mr-comment-requires-confirm`
- `skills/way2cr/tests/`：用本地假 CLI 覆盖两类平台、三种目标、过期、关闭与部分失败

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
- 对真实 MR 只读运行 `check-mr` 与 `publish` 预览
