# 修复 render 纯 Markdown 输出、标准化 MR 测试环境与主仓定位

- target: skills/way2cr
- mode: update
- patch: 20261202-120511-mr-render-test-resolve
- risk: medium
- status: proposed

## Intent

解决 MR 审查链路中暴露的三项机械行为问题，保持 `SKILL.md` 不变并维持只读审查边界：
1. 修复 `render` 输出契约不一致：为 `reviewctl.py render` 增加 `--output <path>` 与 `--raw-markdown` 以安全产出纯 Markdown 评论正文，同时保持默认 JSON 输出兼容；更新 `references/builtin-review.md` 与 `references/mr-mode.md` 禁止将默认 JSON 重定向为评论文件。
2. 标准化 MR 临时测试环境：新增 `reviewctl.py test-mr` 机械入口，在 `/tmp` 导出指定 ref（不修改目标仓工作区）、自动复用目标仓本地 `go.sum`、将完整日志写入 `/tmp` 并只向终端输出包级结果与失败摘要、支持对照基线 ref 区分新增失败与预存失败。
3. 改进 `resolve-repo` 主仓判定与 `origin` 校验：支持可选 `--project` / `--host` / `--mr-url`，先严格校验 `origin` URL 与目标项目一致（不匹配直接报错，禁止猜测），多命中时优先 `codes/` 下主仓（`.git` 为目录而非 linked worktree），其次唯一主仓，仍无法唯一确定时返回 `candidates`。

## Conflict check

none

## Rationale

- `render` 默认输出 JSON，直接重定向会污染评论正文，新增显式文件写入与纯文本开关可同时兼容旧脚本调用方并消除格式误用。
- `git archive` 导出缺少被 `.gitignore` 忽略的 `go.sum` 且全量测试输出易刷屏，独立只读入口可将副作用隔离在 `/tmp` 并给出基线对比结论。
- 多 worktree 场景下平等扫描所有 Git root 容易误判或阻塞，`codes/` 主仓优先配合 `origin` 强校验可在确定性唯一时自动定位并守住安全边界。

## Files

- `skills/way2cr/scripts/reviewctl.py`：新增 `render --output`/`--raw-markdown`、`test-mr` 子命令与 `resolve_repo` 主仓及 `origin` 校验逻辑
- `skills/way2cr/references/builtin-review.md`：更新 MR 评论生成命令为 `render --format full --output /tmp/way2cr-comment.md`
- `skills/way2cr/references/mr-mode.md`：补充 `--mr-url` 主仓定位、`reviewctl test-mr` 跑测入口与纯 Markdown 评论生成规范
- `skills/way2cr/evals/cases.yaml`：更新评论生成期待，新增 `mr-resolve-repo-origin-guard` 与 `mr-test-isolated-env` 用例
- `skills/way2cr/tests/test_skill_contract.py`：新增文档契约守卫断言
- `skills/way2cr/tests/test_reviewctl.py`：新增 `render` 纯 Markdown 回归、`resolve_repo` 主仓/worktree/origin 校验及 `test-mr` 隔离跑测与基线对比单测

## Validation

- `git apply --check --recount skills/way2cr/patches/20261202-120511-mr-render-test-resolve/change.patch`
- `git diff --check -- skills/way2cr/references skills/way2cr/scripts skills/way2cr/tests skills/way2cr/evals`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
- `make check-names && make check-style`
