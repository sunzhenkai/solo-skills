# 补齐低门禁项目直合主干、合后删分支与发版推荐闭环

- target: skills/session-wrap
- mode: update
- patch: 20261129-115308-low-gate-direct-merge-cleanup-release
- risk: medium
- status: proposed

## Intent

完善 `session-wrap` 在无分支保护/无强制评审门禁项目（如个人、内网或单维护者自维护项目）下的收尾闭环：

1. **明确直合主干判据与落地闭环**：在 `references/branch-merge.md` 中将「无分支保护与强制评审/CI 门禁（如个人、内网或单维护者自维护项目）」纳入直接合入默认分支推荐依据，并补齐「直接合入默认分支」确认后的落地顺序（合入 → 获确认后推送 → 安全删除已合入临时分支与关联临时 worktree）。
2. **补齐合入后清理闭环**：在 `SKILL.md` 与 `references/branch-merge.md` 中明确「本轮拟合入主分支」时同步评估并默认推荐删除已合入的临时分支（含为保留 `Merge branch ...` 历史而新建的临时分支），不因第一轮尚未合入或尚未建分支而漏掉清理项。
3. **修正发版/部署推荐裁决**：在 `references/release-deploy.md` 中将「影响面与项目属性」与「本轮合入路径」纳入只读核对与推荐裁决——对于本轮拟直接合入默认分支、无外部评审等待、影响面可控且原始场景已验证闭环的项目，推荐在合入主干后推进发版/部署（写明版本号/tag 规则、渠道/环境与前置合入顺序），不再以已通过的本地验证或预览作为「先本地看效果、暂不发」的理由。

非目标：不改变完成度门禁、合入与发版分题及授权隔离边界，不触碰其他 skill。

## Conflict check

none（同步更新 `SKILL.md`、`references/branch-merge.md`、`references/release-deploy.md`、`tests/test_session_wrap_contract.py` 与 `evals/cases.yaml`，保持 `SKILL.md` 最小增量与原有授权隔离约束）

## Rationale

原有规则按第一轮静态快照判断是否清理与发版：`branch-merge.md` 第 3 节只写了提 MR/PR 落地而缺直合主干落地与删分支步骤；`release-deploy.md` 只看「当下是否已合入默认分支」，导致虽已实测与真实预览确认且本轮将直合主干，仍机械推荐暂不发版。将治理门禁、本轮合入路径与影响面纳入核对与裁决，并同步守卫契约测试与 eval 用例，可消除上述闭环缺口。

## Files

- `skills/session-wrap/SKILL.md`：第 1 节代码交付闭环第 4 条纳入「本轮拟合入主分支」与合入后同步删已合入临时分支
- `skills/session-wrap/references/branch-merge.md`：补齐低门禁项目直合判据、合入后清理闭环与直接合入默认分支落地步骤
- `skills/session-wrap/references/release-deploy.md`：新增影响面与项目属性核对，按本轮合入路径与影响面调整发版/部署推荐裁决
- `skills/session-wrap/tests/test_session_wrap_contract.py`：新增 `test_low_gate_direct_merge_cleanup_and_release_recommendation` 契约测试
- `skills/session-wrap/evals/cases.yaml`：新增 `personal-intranet-direct-merge-cleanup-and-release` 用例

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261129-115308-low-gate-direct-merge-cleanup-release/change.patch`
- `git diff --check -- skills/session-wrap/SKILL.md skills/session-wrap/references/branch-merge.md skills/session-wrap/references/release-deploy.md skills/session-wrap/tests/test_session_wrap_contract.py skills/session-wrap/evals/cases.yaml`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
- `make check-names && make check-style`
