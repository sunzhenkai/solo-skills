# 强化 MR 准备链路、评论渲染格式与受遮蔽变更包定向补跑

- target: skills/way2cr
- mode: update
- patch: 20261218-125000-mr-prepare-render-test-hardening
- risk: medium
- status: proposed

## Intent

针对 MR/PR 审查高频执行中暴露的三处机械与契约缺陷，在保持只读边界与确认门禁不变的前提下做内聚加固：

1. **MR 一站式准备与远端跟踪分支同步**：
   - 在 `scripts/reviewctl.py` 新增 `prepare-mr --url <url> [--repo <hint>] [--exclude <csv>] [--export-dir <dir>] [--skip-fetch] [--prefs <path>]`，单命令串联 `parse-mr` → `resolve-repo`（`origin` 强校验）→ `glab`/`gh` 拉元信息与讨论 → `git fetch` → `preview` → `probe`，并支持按需导出 `diff.patch` 与 MR HEAD 变更文件快照供无 shell 只读 subagent 直接读取。
   - 修正 `git fetch` refspec 为显式远端跟踪映射 `"+refs/heads/<target_branch>:refs/remotes/origin/<target_branch>"` + `"+merge-requests/<iid>/head:refs/code-review/mr-<iid>"`（GitHub 用 `pull` / `pr-<iid>`），消除仅更新 `FETCH_HEAD` 导致 `origin/<target_branch>` 陈旧的静默缺陷。
2. **报告渲染标题去重、外发评论格式与文档参数纠偏**：
   - `comments[]` 支持可选 `title` 字段；未显式提供时取 `content` 首行，并在 `render_full` 检测到多行 `content` 首行与标题完全一致时自动剥离正文首行重复。
   - `render` 新增 `--format comment`（省略归档用 YAML frontmatter，缺失 `elapsed` 时不打印 `elapsed=?`），保持 `--format full` 与 `write` 归档格式向后兼容。
   - 修正 `references/mr-mode.md` 附录 `prefs set` 参数笔误（`--set-default-engine <engine>` → `--default-engine <engine>`）。
3. **`test-mr` 受预存失败遮蔽的变更包识别与定向补跑**：
   - 在 Go 默认测试模式下对照 `--base-ref` 计算变更涉及的 Go 包；当变更包同时落入 `preexisting_failures` 时（如前序测试 `os.Exit` 中断全包），从 diff 提取该包新增或修改的 `Test*` 用例在隔离目录定向执行 `go test -count=1 -run '^(...)$' ./<rel_dir>`。
   - 若定向补跑失败，将总状态升格为 `new_failures` 并写入 `new_failed_tests`；若变更包无改动测试函数可补跑，在输出摘要中显式标注 `unverified_changed_packages` 并升格为 `preexisting_with_unverified_changes`，避免误判绿灯。

非目标：不改变四步确认门禁、不新增第三方依赖、不自动修改被审仓库代码或自动发布远程评论。

## Conflict check

none（不涉及其他 Skill 职责边界；同步更新 `SKILL.md`、`references/mr-mode.md`、`references/builtin-review.md`、`evals/cases.yaml` 与 `tests/` 保持单一真源一致）

## Rationale

- 原 MR 流程需串行调用 7 条独立命令且手工导出只读快照，单命令 `prepare-mr` 可把多轮外部探测压缩为 1 次，同时通过显式远端跟踪 refspec 消除本地 `origin/<target_branch>` 陈旧风险。
- 复用带 YAML frontmatter 的 `--format full` 直接发 MR 评论，既容易产生 `elapsed=?` 与 frontmatter 噪音，又因多行 `content` 首行作标题而在正文中重复打印标题；拆分 `--format comment` 并去重首行可彻底解决。
- 仅按包集合差集判断 `preexisting_only` 会在预存 `os.Exit` 中断场景下掩盖 MR 在同一包内新增测试的真实状态；提取变更包与变更 `Test*` 定向补跑是通用且低成本的 L2 机械防呆。

## Files

- `skills/way2cr/scripts/reviewctl.py`：新增 `prepare-mr` 子命令（含显式远端 refspec 与 `--export-dir` 快照导出）、`render --format comment` 与标题去重、`test-mr` 变更包遮蔽检测与定向补跑
- `skills/way2cr/SKILL.md`：第 1 步优先指引 `prepare-mr`，第 4 步 MR 评论生成切换为 `--format comment`
- `skills/way2cr/references/mr-mode.md`：以 `prepare-mr` 作为默认起手入口、修正手动 `git fetch` 远端跟踪 refspec、补充 `test-mr` 变更包定向补跑说明、第 9 步切换 `--format comment`、修正附录 `--default-engine` 参数
- `skills/way2cr/references/builtin-review.md`：补充 `--export-dir` 只读快照输入说明、result JSON 增加可选 `title` 字段、第 8 步更新 MR 评论命令为 `--format comment`（保留 `--format full` 归档说明）
- `skills/way2cr/evals/cases.yaml`：同步 `mr-fetch-only`、`mr-comment-requires-confirm`、`mr-test-isolated-env` 期望
- `skills/way2cr/tests/test_skill_contract.py`：新增 `prepare-mr`、显式远端 refspec、`--format comment`、`--default-engine` 与变更包定向补跑契约断言
- `skills/way2cr/tests/test_reviewctl.py`：新增 `prepare_mr`（含陈旧 `origin/main` 同步与 `--export-dir` 快照）、`render --format comment` 与标题去重、`test_mr` 遮蔽变更包定向补跑（通过/失败/未验证）单测

## Validation

- `git apply --check --recount skills/way2cr/patches/20261218-125000-mr-prepare-render-test-hardening/change.patch`
- `git diff --check -- skills/way2cr/SKILL.md skills/way2cr/references skills/way2cr/scripts skills/way2cr/tests skills/way2cr/evals`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
- `make check-names && make check-style`
