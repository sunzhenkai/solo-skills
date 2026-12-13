# Result: audit-skill.sh 增加 perl PCRE 回退，兼容无 GNU grep 的环境

- **Status**: applied（本地已验证，未提交 / 未推送）
- **Mode**: update
- **Risk**: medium

## 落地
- `skills/skills-store/scripts/audit-skill.sh`：PCRE 匹配器改为 `grep -P` 优先、`perl -ne` 回退（`qr{$ENV{PAT}}i` 编译规则，保留 `-i` 语义），两者皆无仍 exit 3；新增 `pcre_grep_n` / `pcre_grep_qi` 承接 `grep -nPi` 与 `grep -qiP` 的 4 处调用；`=[[:space:]]*["'\`]` 改用 `grep -qE`；`$arg；` 改 `${arg}；` 避开 8-bit locale 下的变量名吞并。
- `skills/skills-store/SKILL.md`：退出码 3 的依赖说明补「支持 PCRE 的 `grep -P` 或 `perl`」。
- `tests/test_skills_store_contract.py`：补 perl 回退静态断言。

## 验证
- 改动前（本机 macOS，BSD grep 无 `-P`）：`python3 -m pytest skills/skills-store/tests -q` → **43 failed, 8 passed**（审计全部 exit 3）
- 改动后：**51 passed**（同一批行为用例即 perl 回退与 `grep -P` 的语义对照）
- `bash skills/skills-store/scripts/audit-skill.sh skills/commit-push` → 0 阻断、2 警告（`skip_hooks` 命中 SKILL.md 与契约测试里对 `--no-verify` 的正常引用，与 GNU grep 环境结论一致），exit 1
- 未知参数 → exit 3、用法提示正常；不存在的目录 → exit 3
- `python3 -m pytest skills tests -q` → 820 passed、3 failed（均为 macOS `/private/var` 符号链接导致的既有失败：`test_no_nested_skill_md`、`test_output_style`、`test_atlasctl.test_default_root_...`）
- `make check-style` → OK；`make check-names` → OK
