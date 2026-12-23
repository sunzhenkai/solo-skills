# Wave 1：修复 lint_wiki.py 模板/代码块误报与校验缺口、补全模板必填字段并堵确认绕过口

- target: skills/wiki-data
- mode: update
- patch: 20261208-093800-wave1-lint-templates-and-gates
- risk: high
- status: proposed

## Intent

1. 修复 `scripts/lint_wiki.py`：跳过 `kind == "template"` 的正文死链检查；新增 `strip_code_and_frontmatter()` 跳过 fenced/inline code；新增 `experience.status` 枚举校验（`status_invalid`）；加强 `lint_log` 对 `## ` 行格式与 `date.fromisoformat` 校验；`resolve_md_link` 剥离链接 title 与 query；`parse_inline_list` 反转义 `\"`；非 UTF-8 文件转为可读 error。
2. 补齐 `references/page-types.md` 全部业务页模板（`entity`/`concept`/`experience`/`pitfall`/`ledger`）的 `description:` 与 `sources: []`。
3. 同步更新 `references/lint.md`（新增 `status_invalid`、去冗余并列命令）。
4. 堵住 `references/ingest.md:59`「复杂时先确认再写」绕过口，并在 `references/archive-reopen.md:33` 补齐修改/合并/归档原替代页前的用户确认门禁。
5. 新增回归单测覆盖上述全部场景。

## Conflict check

- 与现有 `test_lint_wiki.py`、`test_wiki_data_contract.py` 全部既有断言兼容。

## Rationale

照 `page-types.md` 初始化 `wiki/templates/` 后首次跑 `lint_wiki.py` 即报 `dead_link`，照模板新建业务页即报 `missing_frontmatter`/`description_missing`；`ingest.md:59` 绕过口会诱发未经确认批量写盘。

## Files

- `skills/wiki-data/scripts/lint_wiki.py`：修复模板/代码块误报、补 `status_invalid`/日志日期/链接 title/转义/非 UTF-8 处理。
- `skills/wiki-data/references/page-types.md`：补全 5 份业务页模板的 `description` 与 `sources`。
- `skills/wiki-data/references/lint.md`：补 `status_invalid` 说明并收敛重复命令示例。
- `skills/wiki-data/references/ingest.md`：收紧步骤 4 归档列表写前确认门禁。
- `skills/wiki-data/references/archive-reopen.md`：`reopen` 涉及改/归档原替代页补写前确认门禁。
- `skills/wiki-data/tests/test_lint_wiki.py`：新增 3 组回归单测。

## Validation

- `git apply --check --recount skills/wiki-data/patches/20261208-093800-wave1-lint-templates-and-gates/change.patch`
- `git diff --check -- skills/wiki-data/scripts skills/wiki-data/references skills/wiki-data/tests`
- `python3 -m unittest discover -s skills/wiki-data/tests -p 'test_*.py'`
- `python3 scripts/check_output_style.py`、`python3 scripts/check_no_project_names.py`
