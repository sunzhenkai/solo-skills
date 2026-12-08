# Wave 0：脱敏公开仓残留隐私并补齐第三方安装安全门禁与运行时只读

- target: skills/project-patterns
- mode: update
- patch: 20261207-233800-wave0-privacy-and-safety-gates
- risk: high
- status: proposed

## Intent

1. 清理 `references/agent-api-ops.md`、`agent-api-access.md`、`agent-friendly-api.md`、`model-provider-management.md` 中遗留的私人项目名（含逃逸 denylist 的下划线拼接前缀）与私有工具命令，替换为中性公开占位符。
2. 在 `references/agent-api-ops.md` 为按外部话术安装第三方 skill 与升级 `project-patterns` 补齐用户明确确认与安全审计硬闸（未确认或审计阻断时不执行全局安装）。
3. 在 `SKILL.md`「沉淀新卡 / 改卡」明确安装副本运行时只读，正式入库须回源仓经 `skill-upgrader` 走 `patches/` 审计；按契约行为变化将 `version` 由 `1.5.0` 升级至 `1.6.0`。
4. 在契约测试中增加防隐私回流、安全审计确认门禁与运行时只读守卫断言。

非目标：本轮不重构 `description` 长度，不修改 `X-Patterns-Version` 协议细节（留待 Wave 2）。

## Conflict check

- 与现有 `test_project_patterns_contract.py`、`test_agent_api_ops_contract.py` 全部既有断言兼容。
- 配套仓级改动：`scripts/check_no_project_names.py` 强化下划线词边界以阻断下划线拼接逃逸。

## Rationale

带下划线前缀的私人项目名曾逃逸 `make check-names`，私有工具命令违反开源仓库公开纪律；按外部话术直接全局安装存在供应链与未授权副作用风险；直接要求在业务会话写 `references/` 违背运行时只读约定。

## Files

- `skills/project-patterns/SKILL.md`：bump `version` 至 `1.6.0`，明确沉淀/改卡运行时只读与源仓 `skill-upgrader` 通道。
- `skills/project-patterns/references/agent-api-ops.md`：脱敏私人项目名与私有密钥工具命令，补齐安装第三方 skill 与升级前确认/安全审计硬闸。
- `skills/project-patterns/references/agent-api-access.md`：脱敏私人项目名、前缀与任务名。
- `skills/project-patterns/references/agent-friendly-api.md`：将先例项目名中性化。
- `skills/project-patterns/references/model-provider-management.md`：将先例项目名中性化。
- `skills/project-patterns/tests/test_project_patterns_contract.py`：新增运行时只读与脱敏守卫测试。
- `skills/project-patterns/tests/test_agent_api_ops_contract.py`：新增安全审计确认门禁与防私有词回流守卫测试。

## Validation

- `git apply --check --recount skills/project-patterns/patches/20261207-233800-wave0-privacy-and-safety-gates/change.patch`
- `git diff --check -- skills/project-patterns/SKILL.md skills/project-patterns/references skills/project-patterns/tests`
- `python3 -m unittest discover -s skills/project-patterns/tests -p 'test_*.py'`
- `python3 scripts/check_no_project_names.py`、`python3 scripts/check_output_style.py`
