# Proposal: audit-skill.sh 增加 perl PCRE 回退，兼容无 GNU grep 的环境

- **Target**:
  - `skills/skills-store/scripts/audit-skill.sh`
  - `skills/skills-store/SKILL.md`
  - `skills/skills-store/tests/test_skills_store_contract.py`
- **Risk**: medium（安全审计工具的匹配器选择逻辑；检测规则本身未改）

## Problem
`audit-skill.sh` 的 20 条规则全部依赖 PCRE（lookahead / lookbehind / 内联 `(?i)`）。入口只探测 `grep -P`，macOS 自带 BSD grep 不支持 `-P`，脚本按 fail-closed 直接 exit 3，导致 `make skills-lock-update` 在此类环境完全无法审计、重锁被阻断；使用者只能额外安装 GNU grep 才能跑通。

## Changes
1. 匹配器改为两段解析：`grep -qP` 可用时仍走 GNU grep；否则回退到 `perl -ne`（PCRE 语义与 `grep -P` 对齐，macOS / Linux 普遍自带），两者都不可用才 exit 3，fail-closed 语义不变。
2. 新增 `pcre_grep_n` / `pcre_grep_qi` 两个等价封装承接 `grep -nPi` 与 `grep -qiP` 的调用点；`=[[:space:]]*["'\\`]` 这类无 PCRE 依赖的匹配改用 `grep -qE`。
3. `SKILL.md` 的退出码 3 说明同步为「支持 PCRE 的 `grep -P` 或 `perl` / `file`」。
4. 参数/用法报错里 `$arg；` 改为 `${arg}；`：全角标点紧跟变量展开时，8-bit locale 下 bash 会把首字节并入变量名并触发 `unbound variable`，未知参数分支因此返回 1 而非 3。
5. 契约测试补静态断言：脚本保留 perl 回退分支。

## Verification
- `python3 -m pytest skills/skills-store/tests -q`（改动前本机 43 failed / 8 passed，改动后应全绿：43 条行为用例即 perl 回退的语义对照）
- `python3 -m pytest skills tests -q`
- `make check-style`、`make check-names`
