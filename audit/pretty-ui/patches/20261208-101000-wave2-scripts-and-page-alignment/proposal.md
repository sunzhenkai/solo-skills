# Proposal: 修复 pretty-ui 三个辅助脚本缺陷并对齐显式触发与单文件降级契约

- **Target**:
  - `skills/pretty-ui/SKILL.md`
  - `skills/pretty-ui/references/system.md`
  - `skills/pretty-ui/references/page.md`
  - `skills/pretty-ui/scripts/palette.py`
  - `skills/pretty-ui/scripts/contrast.py`
  - `skills/pretty-ui/scripts/check_page.py`
  - `skills/pretty-ui/tests/test_pretty_ui_scripts.py`
- **Risk**: medium（修改 3 个 stdlib 脚本并补单测，新增 `disable-model-invocation: true`）

## Problem
1. `SKILL.md` 写明「用户点名 pretty-ui 时使用」但缺少 `disable-model-invocation: true`；`check_page.py` 未注明 `--offline`；`system.md` 未列出 `palette.py --extended/--toward` 与非文字元素可用 `contrast.py --size large`。
2. `page.md` 强制单页附带根 `index.html` 与返回链接，与 `visualize` 降级单文件输出形态冲突。
3. `palette.py` 用 `re.match` 会吞尾部非法字符、未校验 `s/l` 范围在 `0–100`、`--grey` 与 `--base` 同时传入时静默忽略 `--base`。
4. `contrast.py` 未校验 `size` 取值（拼错会静默回退 `normal`），且 `pairs` 非 dict 元素会抛出未捕获异常。
5. `check_page.py` 的 `[F7]` 用整文件 `":focus-visible" not in css` 判断，导致模板自带的 `a:focus-visible` 会屏蔽 `button { outline: none }`；`:hover` `overflow` 告警受全局 `scrollbar-gutter` 字符串豁免。

## Changes
1. `SKILL.md` 增加 `disable-model-invocation: true` 并补充 `--offline` 用法；`system.md` 补齐 `--extended`/`--toward` 与 `--size large` 非文字说明；`page.md` 补 `visualize` 降级或用户指定单文件时的免根索引约定。
2. 修复 `palette.py`（`re.fullmatch`、`0<=s,l<=100`、`--base`/`--grey` 互斥组）、`contrast.py`（校验 `size` 与 `pairs` 结构）、`check_page.py`（按选择器检查 `[F7]`、移除 `:hover` `overflow` 的全局 `scrollbar-gutter` 豁免）。
3. 在 `tests/test_pretty_ui_scripts.py` 增加对应回归单测。

## Verification
- `python3 -m unittest discover -s skills/pretty-ui/tests -p 'test_*.py'`
- `make check-names && make check-style`
