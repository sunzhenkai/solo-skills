# 增补 Vault Audited 协议与前置判型

- target: skills/skill-upgrader
- mode: update
- patch: 20261202-143000-vault-skill-protocol
- risk: medium
- status: proposed

## Intent

为没有 Git 仓库根、但由外部版本化 vault（如含 `.senv-owned` 受管快照标记）托管的 Skill 增补前置判型与 Vault Audited 更新流程，避免误入 Git patch 流程并在无 Git 根时白读文档后中断。不改变现有 Git 托管 Skill 与无版本管理非 Git 目录的既有门禁。

## Conflict check

none（保留 `patch-protocol.md` 原有 Git 门禁句，满足 `test_skill_upgrader_gate_lock.py`）

## Rationale

外部 vault 托管的私有 Skill 原生通过版本快照与回滚命令追踪变更，但本地安装目录不含 `.git`。通过 Step 0 单命令前置判型分流至 `references/vault-protocol.md`，可在临时目录用 `git diff --no-index` 生成审计 diff 并保留版本回滚点，兼顾审计性与包体积约束。

## Files

- `skills/skill-upgrader/SKILL.md`：在「Patch 目录协议」补充前置判型与 `references/vault-protocol.md` 指针
- `skills/skill-upgrader/references/workflow.md`：在 Step 1 补充前置判型分流说明
- `skills/skill-upgrader/references/vault-protocol.md`：新增 Vault Audited 协议正文
- `skills/skill-upgrader/tests/test_skill_upgrader_contract.py`：新增 `VaultProtocolContract` 契约测试

## Validation

- `git apply --check --recount skills/skill-upgrader/patches/20261202-143000-vault-skill-protocol/change.patch`
- `python3 -m pytest`
- `make check-names`
- `make check-style`
