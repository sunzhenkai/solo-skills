# Codeup MR 查询与合并路径

- target: skills/repo-manager
- mode: update
- patch: 20261215-155300-codeup-mr-merge
- risk: medium
- status: proposed

## Intent

在 `repo-manager` 的 Git 远端操作细则中补齐 Codeup 变更请求的查询与合并步骤，让后续执行者不再把 `grepom mr`（仅创建）或只适用于 GitLab 的 `glab` 当作合并工具。不改现有创建、推送、鉴权或门禁规则，不新增依赖。

## Conflict check

- 现有 `grepom mr`、`glab mr create`、secret scan 与确认规则保持不变；新增小节明确三者边界。
- 合并仍遵守“远端写操作先取得用户明确确认”；删除远端源分支仍为独立授权。
- 仅改动 `repo-manager` 的 Git 操作参考，不涉及其他 skill 的职责。

## Rationale

一次 Codeup 合并实操中，`grepom` v0.1.16 只有创建 MR 的命令；`grepom mr` 先因未注入 `${CODEUP_TOKEN}` 失败，旧 v4 路径与阿里云 CLI 也未能完成。最终通过实测成功的云效 OAPI v1 `POST .../changeRequests/{localId}/merge`（`mergeType: squash`、`x-yunxiao-token`）合入，并在合并前确认 `TO_BE_MERGED` / `NO_CONFLICT` / `allRequirementsPass`。把已验证的路径预检、合并与对账步骤写入按需加载的参考，缩短下次同类操作并避免盲试写接口。

## Files

- `skills/repo-manager/references/git-ops.md`：在 MR/PR 小节新增 Codeup OAPI v1 查询与合并说明，保留已有 GitLab/GitHub/grepom 内容。

## Validation

- 应用前：`git apply --check --recount <change.patch>` 通过。
- 应用后：`git diff --check -- skills/repo-manager`、`python3 -m unittest discover -s skills/repo-manager/tests -p 'test_*.py'`、`make check-style`（或仓库声明的等价检查）；确认 frontmatter 与现有引用未变化、无凭据或私有主机信息。
- 代码评审确认后再应用；不自动 commit/push/sync。
