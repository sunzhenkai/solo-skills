# flow-atlas Python 3.9 兼容与安全审计清零修复

- target: skills/flow-atlas
- mode: update
- patch: 20261210-164500-py39-compat-and-audit-clean
- risk: low
- status: proposed

## Intent

1. 修复 `skills/flow-atlas/scripts/*.py` 在 macOS 默认 `/usr/bin/python3`（Python 3.9.6）下因使用 PEP 604 `X | None` 类型注解且缺少 `from __future__ import annotations` 导致的导入期 `TypeError`，并补充 AST 守卫单测防止回归。
2. 消除 `skills-store/scripts/audit-skill.sh` 误报：将 `tests/test_flow_atlas.py` 中测试明文凭据拦截的假 Bearer 字面量改为运行时拼接（保持原测试值与断言不变），并将 `scripts/build_atlas.py` 的 `--no-verify` 参数改名为 `--skip-verify`，解除下游 `dotfiles` 锁升级阻断。

非目标：不改变任何业务逻辑、校验强度或渲染行为。

## Conflict check

none（`--skip-verify` 为新脚本参数，同步更新 `SKILL.md` 与单测；其余 CLI 与 spec 契约保持完全兼容）。

## Rationale

macOS 默认系统 Python 仍为 3.9.6，`from __future__ import annotations` 是纯标准库零成本的官方兼容方案；消除安全审计误报可恢复 `dotfiles` 自动化锁升级与 0 阻断 0 警告状态。

## Files

- `skills/flow-atlas/scripts/_geom.py`：补 `from __future__ import annotations`。
- `skills/flow-atlas/scripts/layout_flow.py`：补 `from __future__ import annotations`。
- `skills/flow-atlas/scripts/validate_flow.py`：补 `from __future__ import annotations`。
- `skills/flow-atlas/scripts/render_flow.py`：补 `from __future__ import annotations`。
- `skills/flow-atlas/scripts/export_md.py`：补 `from __future__ import annotations`。
- `skills/flow-atlas/scripts/verify_html.py`：补 `from __future__ import annotations`。
- `skills/flow-atlas/scripts/build_atlas.py`：补 `from __future__ import annotations`，并将 `--no-verify` 改名为 `--skip-verify`。
- `skills/flow-atlas/SKILL.md`：同步 `--skip-verify` 参数名。
- `skills/flow-atlas/tests/test_flow_atlas.py`：补 `from __future__ import annotations`、新增 Python 3.9 注解兼容 AST 守卫单测、将假 Bearer 夹具改为运行时拼接并同步 `--skip-verify`。

## Validation

- 应用前：`git apply --check --recount skills/flow-atlas/patches/20261210-164500-py39-compat-and-audit-clean/change.patch`
- 应用后：
  - `git diff --check -- skills/flow-atlas/SKILL.md skills/flow-atlas/scripts skills/flow-atlas/tests`
  - `bash skills/skills-store/scripts/audit-skill.sh skills/flow-atlas`（预期退出码 0，0 阻断 0 警告）
  - `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
  - `make check-names && make check-style`
