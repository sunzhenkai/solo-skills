# Proposal: 下沉 commit-push 密钥命中核验与豁免细则至 references/secret-scan.md

- **Target**:
  - `skills/commit-push/SKILL.md`
  - `skills/commit-push/references/secret-scan.md` (new)
  - `skills/commit-push/tests/test_commit_push_contract.py`
- **Risk**: low（信息阶梯下沉，保留 SKILL.md 全部主路径安全门禁）

## Problem
`commit-push/SKILL.md` 达 7,659 B，其中 `## push 前扫密钥` 的命中核验、豁免写入与 `-f` 分支（仅扫描命中时才触发）占 ~1.5 KB。

## Changes
1. 新增 `references/secret-scan.md` 承载前置只读预检参数、命中核验与误报豁免（`gitleaks.toml`/`.gitleaksignore`/`-f`）细则。
2. `SKILL.md` 保留探测、`grepom push --` 替换、禁绕过与无 `grepom` 兜底，并用一层直链指向 `references/secret-scan.md`。
3. 同步 `tests/test_commit_push_contract.py` 校验两份文件与直链。

## Verification
- `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`
- `make check-style`
