# Wave 0：收紧 commit/push 授权边界、共置 grepom push 并修复冲突脚本崩溃

- target: skills/commit-push
- mode: update
- patch: 20261207-234400-wave0-safety-and-conflict-script
- risk: high
- status: proposed

## Intent

1. 在 `SKILL.md` 明确意图授权映射：仅说「提交 / commit」默认只落本地 commit（不自动 push）；明确「提交并推送 / commit and push」才执行 `commit + push`；仅说「push / 推送」只走 Push。
2. 在「提交并推送」节共置仓库根 `grepom push -- -u <remote> HEAD`（首选）与无 `grepom` 时的 `git push`，去除硬编码 `origin`，补齐默认分支可观察判定与仓内 `.gitleaksignore` 纳入提交说明。
3. 在首轮内联采集命令补齐 git 进行态探测（`MERGE_HEAD`/`CHERRY_PICK_HEAD`/`rebase-*`）与 unborn HEAD 兼容，并将 `untracked >15` 纳入大改动分流。
4. 修复 `scripts/commit_push_context.sh --conflicts`：启用 `core.quotepath=false` 支持非 ASCII 路径、处理 delete/modify 缺失文件与二进制冲突不崩溃、`awk` 识别 `diff3` 的 `|||||||` base 分隔块。
5. 补齐冲突脚本回归测试与授权边界契约测试。

## Conflict check

- 更新了 `test_commit_push_contract.py` 中原锁死 `git push -u origin HEAD` 的单条断言以匹配新共置命令块；与 `session-wrap` / `way2ship` 协作规则兼容。

## Rationale

旧正文对仅说「提交」默认连带 push 存在未经授权推送风险；主执行块硬编码裸 `git push -u origin HEAD` 易诱导跳过 `grepom push` 密钥扫描与推错 remote；冲突脚本遇到 delete/modify 或中文路径会直接崩溃终止盘点。

## Files

- `skills/commit-push/SKILL.md`：修正意图授权、共置 `grepom push` 与 `<remote>`、强化首轮状态探测与 `.gitleaksignore` 闭环，精简冗句保持在 8KB 以内。
- `skills/commit-push/scripts/commit_push_context.sh`：修复 `core.quotepath=false`、modify/delete 与二进制冲突容错、`diff3` 块解析。
- `skills/commit-push/tests/test_commit_push_contract.py`：同步共置命令断言并新增授权边界、modify/delete、非 ASCII 路径与 `diff3` 单测。

## Validation

- `git apply --check --recount skills/commit-push/patches/20261207-234400-wave0-safety-and-conflict-script/change.patch`
- `git diff --check -- skills/commit-push/SKILL.md skills/commit-push/scripts skills/commit-push/tests`
- `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`
- `python3 scripts/check_output_style.py`、`python3 scripts/check_no_project_names.py`
