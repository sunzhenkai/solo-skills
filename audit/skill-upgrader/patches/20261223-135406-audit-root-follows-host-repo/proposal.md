# 审计目录跟随宿主仓声明的审计根

- target: skills/skill-upgrader
- mode: update
- patch: 20261223-135406-audit-root-follows-host-repo
- risk: medium
- status: proposed

## Intent

引入 `<audit-dir>`：宿主仓 `AGENTS.md` 声明审计根时用它，未声明时仍等于 `<skill-dir>`。非目标：不改 patch 流程、风险门禁与历史记录内容。

## Conflict check

gate_lines.txt 中三行随占位符同步；本仓 `AGENTS.md` 声明 `audit/<id>/`。

## Rationale

审计历史占安装体积的大头，且运行时从不读取。

## Files

- skills/skill-upgrader/SKILL.md
- skills/skill-upgrader/references/evolve.md
- skills/skill-upgrader/references/layout.md
- skills/skill-upgrader/references/patch-protocol.md
- skills/skill-upgrader/references/workflow.md
- skills/skill-upgrader/tests/gate_lines.txt
- skills/skill-upgrader/tests/test_skill_upgrader_contract.py

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- 未设行为案例
