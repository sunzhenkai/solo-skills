# Wave 0：修复 audit-skill.sh 跨行降级漏洞并补全生命周期与确认门禁

- target: skills/skills-store
- mode: update
- patch: 20261207-234000-wave0-audit-security-and-lifecycle
- risk: high
- status: proposed

## Intent

1. 修复 `scripts/audit-skill.sh` 的单文件跨行严重度污染漏洞（循环内每行重置 `sev="$base_sev"`），防止先出现 fixture/测试字面量后把后续真实凭据或提示注入静默降级为 `warn`。
2. 强化脚本边界：`hardcoded_secret`/`bearer_literal` 命中输出脱敏掩码（`.audit-allow` 仍基于原始片段判定）、排除 `.pytest_cache/` 与 `__pycache__/`、`--json` 补充 `exempt` 计数、参数/目录/依赖错误（含缺少 `file`）统一 `exit 3` 与阻断 `exit 2` 解耦。
3. 修复 `SKILL.md` 与 `references/cli.md`：移除步骤 2 在分步子 shell 中自毁临时目录的 `EXIT trap` 并补全非 GitHub URL 克隆分支；补齐 `update` 上游来源解析预审流程与 `remove` 先 `list` 确认门禁；泛化第一方源仓同步表述、清理 `.audit-allow` 死条目，并补齐回归单测。

## Conflict check

- 与现有 `test_skills_store_contract.py` 全部既有断言兼容；`SelfScanPasses` 收紧为直接要求 `exit 0` 无阻断。

## Rationale

`sev` 未在 `while` 循环内重置构成可被构造绕过的安全漏洞；步骤 2 `EXIT trap` 会在分步执行时立即删除临时克隆目录；`update` 缺来源定位与 `remove` 缺确认门禁会削弱审计与防误删闭环。

## Files

- `skills/skills-store/scripts/audit-skill.sh`：修复 `sev` 重置漏洞、脱敏密钥片段、排除缓存目录、`--json` 补 `exempt`、参数/依赖错误改 `exit 3` 并检测 `file`。
- `skills/skills-store/SKILL.md`：更新退出码表、移除步骤 2 `trap`、补非 GitHub 克隆、`update` 来源预审、`remove` 确认门与通用源仓同步说明。
- `skills/skills-store/references/cli.md`：同步 `remove` 与 `update` 动作映射。
- `skills/skills-store/.audit-allow`：移除第 18 行失效死条目。
- `skills/skills-store/tests/test_skills_store_contract.py`：新增 5 项回归测试并收紧自扫断言。

## Validation

- `git apply --check --recount skills/skills-store/patches/20261207-234000-wave0-audit-security-and-lifecycle/change.patch`
- `git diff --check -- skills/skills-store/SKILL.md skills/skills-store/references skills/skills-store/scripts skills/skills-store/.audit-allow skills/skills-store/tests`
- `python3 -m unittest discover -s skills/skills-store/tests -p 'test_*.py'`
- `bash skills/skills-store/scripts/audit-skill.sh skills/skills-store`
- `python3 scripts/check_no_project_names.py`、`python3 scripts/check_output_style.py`
