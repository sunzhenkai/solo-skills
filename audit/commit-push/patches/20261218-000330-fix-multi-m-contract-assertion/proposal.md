# 修正多 -m 提交契约测试断言作用域

- target: skills/commit-push
- mode: update
- patch: 20261218-000330-fix-multi-m-contract-assertion
- risk: low
- status: proposed

## Intent

修正 `skills/commit-push/tests/test_commit_push_contract.py` 中 `test_commit_uses_multi_m_without_command_substitution_and_lazy_secret_ref` 的断言作用域：仅校验 `## 提交并推送` 下的 `bash` 代码块不含 `$(cat <<'EOF'`，并校验整节不含 `git commit -m "$("`，避免误命中正文说明句中的 `免 $(cat <<'EOF') 破坏前缀审批`。

非目标：不修改 `SKILL.md` 行为或任何安全门禁。

## Conflict check

none（仅修正测试文件单条断言，不触及任何生产说明或他处引用）。

## Rationale

上一轮 patch `20261217-235500-compact-collect-and-multi-m-commit` 中该新增断言对整节执行 `assertNotIn("$(cat <<'EOF'", sec)`，与正文解释句冲突。改为校验代码块与命令形态后，仍能准确拦截回退到命令替换模板，同时允许正文解释原因。

## Files

- `skills/commit-push/tests/test_commit_push_contract.py`：将断言作用域精确到 `bash` 代码块并增加 `git commit -m "$("` 负向断言

## Validation

- 应用前：`git apply --check --recount skills/commit-push/patches/20261218-000330-fix-multi-m-contract-assertion/change.patch`
- 应用后：`git diff --check -- skills/commit-push/SKILL.md skills/commit-push/references/secret-scan.md skills/commit-push/tests/test_commit_push_contract.py`
- 单测与门禁：`python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`、`python3 -m unittest discover -s tests -p 'test_*.py'`、`make check-names`、`make check-style`
