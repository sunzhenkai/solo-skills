# 替换 flow-atlas 中的「大白话 / 人话」标签与文案

- target: skills/flow-atlas
- mode: update
- patch: 20261224-120500-replace-plain-buzzwords
- risk: low
- status: proposed

## Intent

将 `flow-atlas` 的描述、文档、前端标签与 Markdown 导出中的「大白话 / 白话 / 人话」统一改为平实名词（「简述」「结论」「核心逻辑解读」），保持内容直白易懂的同时移除自我标榜修饰词：

1. `skills/flow-atlas/SKILL.md` 与仓根 `README.md`：`可搜索概念与大白话索引` → `可搜索概念与简述索引`。
2. `skills/flow-atlas/assets/canvas_template.html` 与 `skills/flow-atlas/scripts/export_md.py`：渲染标签与 Markdown 引用标签由 `大白话` 改为 `简述`。
3. `skills/flow-atlas/scripts/render_flow.py`：核心逻辑解读弹窗的 `title` 与 `aria-label` 移除 `白话`。
4. `skills/flow-atlas/README.md`、`references/spec-schema.md`、`references/ui-principles.md`、`evals/cases.yaml`、`examples/order-payment-flow.spec.json`：同步替换对应文案与目录锚点。

Non-goals: 不改动 JSON schema 字段名 `plain`、CSS 类名 `.plain-tag` 或布局/校验逻辑。

## Conflict check

none — 仅替换文案与展示标签，不改 schema 键名与测试契约。

## Rationale

`大白话`、`一句话说人话` 等标签会污染生成的图谱、导出的 Markdown 与 skill 索引展示；改用 `简述`、`结论` 等平实名词既保留原本的易读定位，也与全局指令保持一致。

## Files

- `skills/flow-atlas/SKILL.md`
- `skills/flow-atlas/README.md`
- `skills/flow-atlas/assets/canvas_template.html`
- `skills/flow-atlas/scripts/render_flow.py`
- `skills/flow-atlas/scripts/export_md.py`
- `skills/flow-atlas/references/spec-schema.md`
- `skills/flow-atlas/references/ui-principles.md`
- `skills/flow-atlas/examples/order-payment-flow.spec.json`
- `skills/flow-atlas/evals/cases.yaml`

## Validation

- `python3 scripts/make_audit_patch.py flow-atlas --out audit/flow-atlas/patches/20261224-120500-replace-plain-buzzwords/change.patch`
- `make check-names && make check-style`
- `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`
