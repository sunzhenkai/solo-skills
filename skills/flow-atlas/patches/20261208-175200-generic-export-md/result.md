# Result: 通用化改造 `export_md.py`

- **验证结果**：
  - `make check-names`：通过（0 命中）
  - `make check-style`：通过（0 告警）
  - `skills/skills-store/scripts/audit-skill.sh skills/flow-atlas`：通过（0 阻断、0 警告）
  - `python3 -m unittest discover -s tests -p 'test_*.py'`：23 passed (1 skipped)
  - `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py'`：6 passed（覆盖默认 `md` 链接与 `--link-style wiki` 双模式，并断言无 `manifest.json` 残留）
