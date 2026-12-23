# 优化 probe 提速、MR 拉取与评论门、builtin 清单

- target: skills/way2cr
- mode: update
- patch: 20261201-170426-probe-mr-builtin-optimize
- risk: medium
- status: proposed

## Intent

优化 `skills/way2cr` 的四处日常痛点，不改其核心四步审查定位：
1. 默认 `reviewctl probe` 仅检测引擎二进制与 `prefs.json`，按需传 `--engine` 时才探测模型/provider，并修复 `ocr llm providers` 表头与提示行过滤，同时支持 `default_engine` 与 `persist_default`（`save=yes|no`）复用。
2. `references/mr-mode.md` 合并两次 `git fetch` 为单次强制 refspec，并补充拉取 MR/PR 既有讨论。
3. 更新 `SKILL.md` 与 `references/mr-mode.md` 的 GitLab 评论发布命令为 `glab mr note create <iid> --repo <url> --resolvable=false < /tmp/way2cr-comment.md`，移除 `GITLAB_TOKEN="$GITLAB_TOKEN"` 硬贴前缀。
4. `references/builtin-review.md` 补充「依赖与发布卫生」检查项及 `save=no` 下 MR 评论前生成与清理临时文件流程。

## Conflict check

none

## Rationale

减少默认 `probe` 阻塞等待与 `ocr` 脏解析，避免 MR force-push 复审失败与重复报告已关闭讨论，避免总览评论阻断合并门与命令前缀失效，并补齐依赖 pin 检查与 `save=no` 评论链路。所有改动均在 `skills/way2cr` 自包含契约测试与 `evals/cases.yaml` 中可验证。

## Files

- `skills/way2cr/SKILL.md`：更新 probe 按需说明、默认引擎复用、新版 `glab mr note create` 与 `GITLAB_TOKEN` 规范（保持 <=7800 B）
- `skills/way2cr/references/mr-mode.md`：单次强制 refspec fetch、拉取既有讨论、新版 `glab mr note create` 与临时文件清理
- `skills/way2cr/references/builtin-review.md`：补充依赖与发布卫生检查项、`save=no` 下 MR 评论渲染与清理流程
- `skills/way2cr/scripts/reviewctl.py`：默认快速 `probe`、按需 `--engine` 探测、修复 `_parse_ocr_providers`、增强 `prefs set`
- `skills/way2cr/evals/cases.yaml`：同步 `mr-fetch-only` 与 `mr-comment-requires-confirm` 预期命令
- `skills/way2cr/tests/test_skill_contract.py`：更新并补充新契约守卫断言
- `skills/way2cr/tests/test_reviewctl.py`：新增默认快速 `probe`、OCR provider 过滤、`prefs` 读写单测

## Validation

- `git apply --check --recount skills/way2cr/patches/20261201-170426-probe-mr-builtin-optimize/change.patch`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
- 实测 `reviewctl.py probe` 耗时 < 2s
