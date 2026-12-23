# Add worktree-setup hook, docs/playbooks, and two-tier CI template to project-init

- target: skills/project-init
- mode: update
- patch: 20261211-171400-worktree-setup-playbooks-two-tier-ci
- risk: medium
- status: proposed

## Intent

将 `scripts/worktree-setup.sh`（兼容 `taskflow --run-setup`）、`docs/playbooks/` 操作手册落点及快/重两级 CI 门禁模板纳入 `project-init` 的 `python-api` 与 `frontend`（Vite / Next.js）脚手架与 `align` 对照基线，不将任何框架名引入 frontmatter。

## Conflict check

none。与 `taskflow`（自举钩子）、`agent-docs`（`docs/playbooks/` 约定）和 `project-atlas`（`atlasctl check` 重门禁）配套，各自建独立 patch 目录。

## Rationale

新建项目若默认缺少 worktree 环境初始化脚本、E2E playbook 和分层 CI 门禁，多 Agent 并发开发时很快会退化为重复摸索环境与缺失验证；纳入脚手架模板后开箱即具备 AI Native 基建基线。

## Files

- `skills/project-init/SKILL.md`：更新「范围」与「交付摘要」，纳入 `scripts/worktree-setup.sh`、`docs/playbooks/` 与两级 CI 模板
- `skills/project-init/references/python-api.md`：补充 Python 路径的 worktree 自举、playbook、两级 CI 及 `align` 对照
- `skills/project-init/references/frontend.md`：补充前端双路径共用的 worktree 自举、`docs/playbooks/e2e.md`、两级 CI 及 `align` 对照
- `skills/project-init/tests/test_project_init_contract.py`：新增契约守卫断言

## Validation

- `git apply --check --recount skills/project-init/patches/20261211-171400-worktree-setup-playbooks-two-tier-ci/change.patch`
- `python3 -m unittest discover -s skills/project-init/tests -p 'test_*.py'`
- `git diff --check -- skills/project-init/SKILL.md skills/project-init/references/python-api.md skills/project-init/references/frontend.md skills/project-init/tests/test_project_init_contract.py`
