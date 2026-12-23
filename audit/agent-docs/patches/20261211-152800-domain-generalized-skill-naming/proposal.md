# 在 Skill 创建指南补充按领域泛化命名原则

- target: skills/agent-docs
- mode: update
- patch: 20261211-152800-domain-generalized-skill-naming
- risk: low
- status: proposed

## Intent

在 skill-authoring.md §3 补充 Skill 命名按领域/职责泛化并预留多平台扩展，不用单一临时产品名锁死。

## Conflict check

none

## Rationale

防止同类业务/平台操作经验按单一产品名建 Skill 后难以扩展到相邻平台。

## Files

- `skills/agent-docs/references/skill-authoring.md`

## Validation

- `git apply --check --recount skills/agent-docs/patches/20261211-152800-domain-generalized-skill-naming/change.patch`
- `git diff --check`
- target tests: `python3 -m unittest discover -s skills/agent-docs/tests`
