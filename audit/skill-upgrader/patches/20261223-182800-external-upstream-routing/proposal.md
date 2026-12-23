# 补齐受管快照型 Skill 的 external 上游分流与源仓定位

- target: skills/skill-upgrader
- mode: update
- patch: 20261223-182800-external-upstream-routing
- risk: low
- status: proposed

## Intent

在 `skills/skill-upgrader/references/vault-protocol.md` 的 Step 0 与流程中明确：命中受管快照标记后，先只读查询管理工具元数据（如 `<vault-cli> skill show <id>`）区分内嵌打包（bundled）与外部上游指针（external）。若为外部 Git 上游指针，不改本地安装副本且不强行覆写为内嵌包，而是先按多仓索引工具（如 `grepom dir` / 仓库台账）定位本机上游源仓，再切回 `patch-protocol.md` 完成提交推送与下游拉取同步。

## Conflict check

none（与 `SKILL.md` 及 `references/patch-protocol.md`、`tests/test_skill_upgrader_contract.py` 无冲突，且保持公开通用占位符，不含私有工具名）。

## Rationale

外部上游指针型 Skill 的本地安装目录不含 `.git` 但含受管标记，旧版 Step 0 将其与内嵌包混为一谈，易导致先修改安装副本、同步时才发现是外链指针并临时盲扫源仓造成返工。

## Files

- `skills/skill-upgrader/references/vault-protocol.md`：Step 0 增加 `bundled` 与 `external` 上游分流判定及本机源仓定位指引。

## Validation

- `git apply --check --recount audit/skill-upgrader/patches/20261223-182800-external-upstream-routing/change.patch`
- `git diff --check -- skills/skill-upgrader`
- `make check-names && make check-style`
- `python3 -m unittest discover -s skills/skill-upgrader/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
