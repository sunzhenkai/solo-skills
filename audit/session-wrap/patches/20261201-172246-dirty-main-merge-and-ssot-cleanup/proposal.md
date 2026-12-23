# 补齐默认分支主工作区脏时的安全合入策略与 SSOT 瘦身

- target: skills/session-wrap
- mode: update
- patch: 20261201-172246-dirty-main-merge-and-ssot-cleanup
- risk: medium
- status: proposed

## Intent

解决 `session-wrap` 评审中发现的 7 项问题：

1. **补齐「worktree 干净但默认分支主工作区脏」的合入与清理策略**：在 `references/branch-merge.md` 核对默认分支所在主工作区状态及脏文件与本分支改动的路径重叠情况，按无重叠/有重叠分级给出带前置保护的可执行合入路径与决策空间。
2. **修复暂不合入与 `taskrail` 归档脱节**：明确仅推送暂不合入且未提 MR/PR 时，默认不自动归档任务为 `done`（保持 `active` 记待合入断点），第二轮终态如实写明代码留在本分支待合入，不归为外部等待。
3. **SSOT 瘦身与去重**：精简 `SKILL.md` 的 `description` 与重复细节，删除无操作沉积句，将三块分类明细、授权隔离细则与延后披露口径收敛到 `references/plan-synthesis.md` 唯一落点，使 `SKILL.md` 体积显著低于 8192 B 上限。
4. **修正示例与契约测试**：修正 `references/plan-synthesis.md` 示例 A（MR 未合入前保留 worktree、统一单行编号索引）并补充对应反例；收敛 `tests/test_session_wrap_contract.py` 的跨文件重复字面锁与否定句锁，新增守卫测试与 `evals/cases.yaml` 边界用例。

非目标：不改变完成度门禁、未完成三选一或先确认后执行原则，不触碰其他 skill。

## Conflict check

none（仅更新 `skills/session-wrap/` 下的 `SKILL.md`、三个 `references/` 文件、`evals/cases.yaml` 与 `tests/test_session_wrap_contract.py`，不触碰其他 skill 或历史 `patches/` 目录）

## Rationale

并行 worktree 开发时默认分支主工作区常有未提交改动；缺少分层保护合入路径与归档联动规则会导致收尾退化为「暂不合入却把任务归档为 done」的半收尾状态。同时 `SKILL.md` 原本已达 8036 B（距 8192 B 仅差 156 B）且存在跨文件重复，通过 SSOT 收敛既能腾出维护空间，也能消除示例与规则的自相矛盾。

## Files

- `skills/session-wrap/SKILL.md`：精简 `description`、收敛重复细则到指针、拆清已合入与未合入清理及 `taskrail` 归档联动、补充终态口径、删除无操作尾注
- `skills/session-wrap/references/branch-merge.md`：新增默认分支主工作区状态及路径重叠核对、无重叠/有重叠分级带保护合入策略、拆分超长单行并补齐暂不合入的归档与汇报口径
- `skills/session-wrap/references/plan-synthesis.md`：标注暂不合入时记待合入断点不直接归档、拆分提问规则长复句、修正示例 A 与补充反例
- `skills/session-wrap/references/release-deploy.md`：删除与 `plan-synthesis.md` 逐字重复的延后披露长句，改为纯反引号指向 `references/plan-synthesis.md`
- `skills/session-wrap/evals/cases.yaml`：新增 `dirty-default-worktree-still-offers-safe-merge-and-cleanup` 边界用例
- `skills/session-wrap/tests/test_session_wrap_contract.py`：解除跨文件镜像字面锁与否定句锁，对齐 SSOT 落点并新增 `test_dirty_default_worktree_merge_and_unmerged_archive_guard`

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261201-172246-dirty-main-merge-and-ssot-cleanup/change.patch`
- `git diff --check -- skills/session-wrap/SKILL.md skills/session-wrap/references/branch-merge.md skills/session-wrap/references/plan-synthesis.md skills/session-wrap/references/release-deploy.md skills/session-wrap/evals/cases.yaml skills/session-wrap/tests/test_session_wrap_contract.py`
- `wc -c skills/session-wrap/SKILL.md`
- `make check-names && make check-style`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
