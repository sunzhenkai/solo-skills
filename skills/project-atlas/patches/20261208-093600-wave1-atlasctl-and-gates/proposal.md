# Wave 1：修复 atlasctl.py draft 判 stale 冲突与 5 处边界缺陷并强化确认门禁

- target: skills/project-atlas
- mode: update
- patch: 20261208-093600-wave1-atlasctl-and-gates
- risk: high
- status: proposed

## Intent

1. 修复 `atlasctl.py` `freshness()` 对 `draft` 页面判 `stale` 导致 `check` 失败的契约冲突：仅 `status == "verified"` 页面参与 `stale` 判定，保障「未覆盖保留 `draft`，不虚构完整性」。
2. 修复 `atlasctl.py` 5 处边界与契约缺陷：`validate_structure` 显式传 `root`（缺 `index.md` 不推错根）；`parse_page` 兼容 CRLF 与任意缩进 YAML 列表并空 `sources:` 解析为 `[]`；抽 `strip_code()` 跳过 fenced/inline code 消除假死链；`build_archify_diagrams` 仅发布页面链接且校验过的图；`command_status` 顶层补齐聚合 `missing_sources`。
3. 优化 `SKILL.md` 与 `references/diagrams.md`：速查命令去掉直接 `--confirm` 改为两步确认示例并补 `--root <atlas>` / `--page <atlas-relative-page>`；在建立与自愈首步前置 `layout.md` / `maintenance.md` 指针；明确 `--out-dir` 放 `diagrams/` 之外并移除易过期的「首版」表述。
4. 在 `tests/test_atlasctl.py` 补齐 4 组回归测试。

## Conflict check

- 与现有 `test_project_atlas_contract.py`、`test_atlasctl.py` 全部既有断言兼容。

## Rationale

`draft` 页被判 `stale` 会迫使 agent 要么删 `sources` 要么伪造 `verified`，击穿核心防虚构门禁；其余 5 处脚本缺陷在常见边界下会触发假报错或发布未校验中间 HTML。

## Files

- `skills/project-atlas/scripts/atlasctl.py`：修复 `draft` 判 `stale` 与 5 处脚本边界/输出契约缺陷。
- `skills/project-atlas/SKILL.md`：修正 `init` 速查确认门禁、显式路径参数与前置 reference 指针。
- `skills/project-atlas/references/diagrams.md`：明确 `--out-dir` 放 `diagrams/` 之外、切目录 `--root` 提示与去掉「首版」。
- `skills/project-atlas/tests/test_atlasctl.py`：新增 4 项确定性回归单测。

## Validation

- `git apply --check --recount skills/project-atlas/patches/20261208-093600-wave1-atlasctl-and-gates/change.patch`
- `git diff --check -- skills/project-atlas/scripts skills/project-atlas/SKILL.md skills/project-atlas/references skills/project-atlas/tests`
- `python3 -m unittest discover -s skills/project-atlas/tests -p 'test_*.py'`
- `python3 scripts/check_output_style.py`、`python3 scripts/check_no_project_names.py`
