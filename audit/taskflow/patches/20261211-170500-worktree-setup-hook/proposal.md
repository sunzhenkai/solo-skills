# Add project-level worktree setup hook to taskflow

- target: skills/taskflow
- mode: update
- patch: 20261211-170500-worktree-setup-hook
- risk: medium
- status: proposed

## Intent

为 `prepare_worktree.py` 增加约定式项目自举钩子探测与可选执行（`.agents/worktree-setup.sh` 或 `scripts/worktree-setup.sh`），减少新建 worktree 后 Agent 反复摸索依赖安装与缓存共享的成本。默认只探测不自动执行，显式传 `--run-setup` 时才在 worktree 根执行。

## Conflict check

none。默认不执行外部脚本，保持原有安全默认与返回字段向后兼容；与 `project-init` 配套（`project-init` 同步将 `scripts/worktree-setup.sh` 纳入脚手架约定）。

## Rationale

多 Agent 并行使用独立 worktree 时，每个项目有不同的依赖与缓存初始化需求；约定式钩子将初始化步骤下沉到项目仓库内，由 `prepare_worktree.py` 统一探测、注入上下文环境变量并在失败时以确定退出码（6）保留现场。

## Files

- `skills/taskflow/scripts/prepare_worktree.py`：新增 `detect_setup_script` / `run_setup_script` 与 `--run-setup` / `--setup-timeout` 参数
- `skills/taskflow/references/worktree.md`：记录项目自举钩子约定、环境变量与退出码 6 行为
- `skills/taskflow/SKILL.md`：在 `prepare_worktree.py` 命令中补充可选 `[--run-setup]`
- `skills/taskflow/tests/test_prepare_worktree.py`：新增默认仅探测、`--run-setup` 成功与失败保留现场 3 个单测

## Validation

- `git apply --check --recount skills/taskflow/patches/20261211-170500-worktree-setup-hook/change.patch`
- `python3 -m unittest discover -s skills/taskflow/tests -p 'test_*.py'`
- `git diff --check -- skills/taskflow/SKILL.md skills/taskflow/references/worktree.md skills/taskflow/scripts/prepare_worktree.py skills/taskflow/tests/test_prepare_worktree.py`
