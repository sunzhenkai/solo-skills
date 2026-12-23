# Wave 1：修复 reviewctl 异常/渲染缺陷、补齐 meta-json 文档并收窄 Claude 只读权限

- target: skills/way2cr
- mode: update
- patch: 20261208-094000-wave1-reviewctl-and-safety
- risk: high
- status: proposed

## Intent

1. 修复 `scripts/reviewctl.py`：`_load_json()` 与 `--plan-md` 捕获 `OSError`/`JSONDecodeError` 转为 `ReviewError`（输出结构化 JSON，不裸抛 traceback）；`render_full`/`render_summary` 仅在 `from`/`to` 非空时拼箭头（消除 `uncommitted`/`commit` 空箭头）；`render_summary` 无发现时保留 `[verified]` 核验摘要。
2. 修正 `SKILL.md`：第 4.4 步 MR 评论命令改用 `--repo https://<host>/<project>` 并明确先 `reviewctl render --format full --output /tmp/way2cr-comment.md`；明确未传 `save=` 默认 `save=no`；第 4.5 步补 git commit/push 授权隔离；体量保持在 7800 B 契约内。
3. 补齐 `references/mr-mode.md` 的 `--meta-json` 字段契约、非 Go 仓 `test-mr --cmd` 参数及 `prefs set` 选项说明。
4. 收窄 `references/external-agents.md` 中 Claude Code 的 `--allowedTools` 为只读 git 白名单，避免赋予不受限 `Bash`。
5. 在 `tests/test_reviewctl.py` 补全空箭头、`[verified]` 保留与缺失文件结构化报错回归测试。

## Conflict check

- 与现有 `test_skill_contract.py`、`test_reviewctl.py` 全部既有断言兼容。

## Rationale

`reviewctl` 缺失文件裸抛 traceback 破坏结构化 CLI 契约，空箭头与丢失 `[verified]` 违反对话摘要规范；`SKILL.md:84` 的 `--repo <url>` 易误传 MR URL；Claude Code 不受限 `Bash` 缺少与 Codex 对等的只读隔离。

## Files

- `skills/way2cr/scripts/reviewctl.py`：结构化异常捕获、`_format_scope()` 消空箭头、`summary` 保留 `[verified]`。
- `skills/way2cr/SKILL.md`：修正 MR 评论 `--repo` 与渲染前置、明确 `save=no` 默认及顺手修 git 授权隔离。
- `skills/way2cr/references/mr-mode.md`：补充 `--cmd`、`--meta-json` 字段与 `prefs set` 选项说明。
- `skills/way2cr/references/external-agents.md`：收窄 Claude Code `--allowedTools` 为只读白名单。
- `skills/way2cr/tests/test_reviewctl.py`：新增 2 项回归测试。

## Validation

- `git apply --check --recount skills/way2cr/patches/20261208-094000-wave1-reviewctl-and-safety/change.patch`
- `git diff --check -- skills/way2cr/scripts skills/way2cr/SKILL.md skills/way2cr/references skills/way2cr/tests`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 scripts/check_output_style.py`、`python3 scripts/check_no_project_names.py`
