# 精简第一轮拍板清单并落实结构化提问工具双通道协作

- target: skills/session-wrap
- mode: update
- patch: 20261129-224005-compact-checklist-and-ask-tool
- risk: medium
- status: proposed

## Intent

重构 `session-wrap` 第一轮「需要你拍板」的输出形态与提问工具协作方式，解决正文膨胀成多行 A/B 试卷与漏调结构化提问工具的问题：

1. **双通道正向拍板**：宿主提供结构化提问工具时必须同步调用承载点选，正文仅保留 1 句现状、单行编号索引（「拟执行 / 本次暂不做」）与「准备帮你做」，不重复展开选项；无提问工具时正文用紧凑单行编号列出推荐与备选。
2. **SSOT 剪枝与降噪**：将拍板选项与多动作排版细则收敛到 `references/plan-synthesis.md`，精简 `SKILL.md` 至 <= 8192 字节；拍板区分「拟执行」与「本次暂不做（可选追加）」，暂缓项只写一句话动作与保护摘要（具体镜像 tag、备份文件名、命令延后到确认执行前亮出）；隐藏无异常只读检查项与已入账 `SUMMARY` 遗留。
3. **干净善后归入「准备帮你做」**：已核对无未提交改动、无独有未推提交的临时分支与 worktree，合入确认后联动删除归入「准备帮你做」；脏改动、未知文件、未合入分支或放弃撤场仍留「需要你拍板」。
4. **非目标**：不改变完成度门禁、未完成三选一、授权隔离红线（提交/push/合入/发版/部署/线上数据变更互不外延）与第二轮四种终态。

## Conflict check

none（同步更新 `SKILL.md`、`references/plan-synthesis.md`、`references/branch-merge.md`、`references/release-deploy.md`、`tests/test_session_wrap_contract.py` 与 `evals/cases.yaml`，全仓无其他 skill 依赖旧文案，并与 `agent-docs` 正文/提问框不重复判据重新对齐）。

## Rationale

此前规则要求「正文必给清单，不单靠结构化提问工具承载」却删去了调用提问工具的正向要求，导致模型既省事漏调提问工具，又在正文把多个二选一展开成多行 A/B 试卷并把暂缓项的具体 tag、备份名、迁移版本全铺出来。按 `writing-for-agents` 的清晰完成条件、SSOT 去重、剪枝与渐进披露原则改造后，可在守住逐项授权隔离的同时把第一轮压回半屏内并恢复交互点选。

## Files

- `skills/session-wrap/SKILL.md`：收敛提问细节至 `plan-synthesis.md`，改为「双通道拍板」，干净临时善后归入「准备帮你做」，省略无异常项与已入账遗留，体量压回 <= 8192 字节
- `skills/session-wrap/references/plan-synthesis.md`：补充「拟执行 / 本次暂不做（可选追加）」、双通道协作、暂缓项细节延后披露、省略无噪音项、多动作示例 C 与更新反例
- `skills/session-wrap/references/branch-merge.md`：明确合入确认后联动删除干净临时分支与 worktree 归入「准备帮你做」
- `skills/session-wrap/references/release-deploy.md`：补充暂缓项在正文只写一句话保护摘要、细节延后到确认执行后亮出
- `skills/session-wrap/tests/test_session_wrap_contract.py`：更新双通道拍板断言并新增 8KB 体积与多动作降噪守卫测试
- `skills/session-wrap/evals/cases.yaml`：更新 `plain-language-short-output` 并新增 `multi-action-compact-with-deferred-deploy-and-ask-tool` 用例

## Validation

- `git apply --check --recount skills/session-wrap/patches/20261129-224005-compact-checklist-and-ask-tool/change.patch`
- `git diff --check -- skills/session-wrap/SKILL.md skills/session-wrap/references skills/session-wrap/tests skills/session-wrap/evals`
- `wc -c skills/session-wrap/SKILL.md`
- `python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
- `make check-style && make check-names`
