# Document merge gate and CI anti-rot hook for project-atlas

- target: skills/project-atlas
- mode: update
- patch: 20261211-171400-merge-gate-and-ci-hook
- risk: low
- status: proposed

## Intent

在 `project-atlas` 正文与 `maintenance.md` 明确将 `atlasctl check --root docs/atlas` 接入合入前检查或 CI 重门禁的规范与退出码契约，把文档防腐化从人工自觉升级为自动门禁。

## Conflict check

none。不改动 `atlasctl.py` 命令集合（保持 `init/status/verify/build/check`）与既有知识库边界；与 `project-init` 的两级 CI 模板配套。

## Rationale

`atlasctl check` 已具备确定性 JSON 与退出码（0/1），将其显式约定为合入前 / CI 重门禁，可防止高并发迭代下 Atlas 页面长期处于过期状态。

## Files

- `skills/project-atlas/SKILL.md`：在「代码变动后的自愈」补充合入前 / CI 重门禁挂钩条目
- `skills/project-atlas/references/maintenance.md`：新增「合入前与 CI 挂钩」小节写明命令与退出码语义
- `skills/project-atlas/tests/test_project_atlas_contract.py`：新增契约守卫断言

## Validation

- `git apply --check --recount skills/project-atlas/patches/20261211-171400-merge-gate-and-ci-hook/change.patch`
- `python3 -m unittest discover -s skills/project-atlas/tests -p 'test_*.py'`
- `git diff --check -- skills/project-atlas/SKILL.md skills/project-atlas/references/maintenance.md skills/project-atlas/tests/test_project_atlas_contract.py`
