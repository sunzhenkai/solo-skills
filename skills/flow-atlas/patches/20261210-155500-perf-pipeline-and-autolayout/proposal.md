# flow-atlas 性能优化、一键流水线与确定性自动布局

- target: skills/flow-atlas
- mode: update
- patch: 20261210-155500-perf-pipeline-and-autolayout
- risk: medium
- status: proposed

## Intent

系统性解决 `flow-atlas` 在复杂多仓链路出图中的三大耗时与返工瓶颈（手算像素坐标、默认全量建模导致 spec 膨胀、多脚本串行与校验盲区），落地 P0 → P1 → P2 全量优化：

1. 抽离共享几何底座 `scripts/_geom.py`，统一布局、校验与渲染的字符宽估算与包围盒计算。
2. 补齐 `scripts/validate_flow.py` 静态校验盲区（`service badge vs lane badge` / `spine` 碰撞、节点越出泳道、水平短段边标签宽度），支持 `meta.mode`（`standard` | `deep`）分级与 `--json` 输出，并静音同服务内无标签普通直连边的缺描述告警。
3. 升级 `scripts/verify_html.py` 支持 macOS / Windows / Linux 标准路径探测与 `--chrome-bin`/`FLOW_ATLAS_CHROME_BIN` 覆盖，纯标准库单进程 CDP 一次完成 DOM、HUD 重叠检测与截图（端口受限时自动降级 CLI），并提供 `--no-default-paths` 保障跨平台单测隔离。
4. 新增 `scripts/build_atlas.py` 一键流水线，单进程串联 `[auto-layout] -> validate -> render -> [verify] -> [export-md] -> [open]`，输出紧凑结构化 JSON 报告与清晰退出码（`0/1/2`）。
5. 在 `SKILL.md` 与 `references/` 引入 `standard`（默认）/ `deep` 双档建模契约，并将 `SKILL.md` 精简至 ≤ 8 KB、正向表述（消除 `make check-style` 体积告警）。
6. 新增纯标准库确定性自动布局与避障路由引擎 `scripts/layout_flow.py`，支持无坐标逻辑拓扑（`lane` / `col` / `tier` / `order` / `parent`）自动排布、跨列独立走廊避障与无碰撞 `labelPos` 搜索，且默认保留已有显式坐标。

非目标：不引入任何 Python 第三方硬依赖、不修改 `assets/canvas_template.html` 前端模板交互契约、不写入任何业务特例或隐私信息。

## Conflict check

none（所有现有脚本 CLI 参数与显式坐标 spec 保持 100% 向后兼容；全仓 grep 确认无其他 skill 依赖 `flow-atlas` 内部文件）。

## Rationale

通过确定性几何引擎替代 LLM 心算坐标、默认 `standard` 档裁剪非核心字段、一键流水线压缩多轮工具往返、单进程 CDP 提速并补齐 Chrome HUD 检测，以及静态校验前置拦截标牌碰撞与去噪，使复杂链路出图提速至数分钟级且一次过检。全部能力仅依赖 Python 3 标准库并配有可重复的单元与端到端测试。

## Files

- `skills/flow-atlas/scripts/_geom.py`：新增共享几何与文本宽度估算模块。
- `skills/flow-atlas/scripts/layout_flow.py`：新增确定性自动布局与避障路由脚本。
- `skills/flow-atlas/scripts/build_atlas.py`：新增一键构建流水线入口。
- `skills/flow-atlas/scripts/validate_flow.py`：复用 `_geom.py`，新增标牌碰撞与短段标签校验、模式分级、`--json` 输出与普通直连边降噪。
- `skills/flow-atlas/scripts/render_flow.py`：复用 `_geom.py`，暴露 `render_spec()` 并支持 `--auto-layout` / `--force-layout`。
- `skills/flow-atlas/scripts/export_md.py`：为 `export_bundle()` 增加 `quiet` 参数以供 `build_atlas.py` 复用而不污染 JSON stdout。
- `skills/flow-atlas/scripts/verify_html.py`：跨平台 Chrome 路径探测、纯标准库单进程 CDP 与 CLI 降级、测试路径隔离。
- `skills/flow-atlas/SKILL.md`：更新为双档模式 + 逻辑拓扑优先 + `build_atlas.py` 主流程，控制体积 ≤ 8 KB。
- `skills/flow-atlas/references/spec-schema.md`：补充 `meta.mode` 双档对照表、分块装配建议与逻辑布局字段契约。
- `skills/flow-atlas/references/ui-principles.md`：对齐自动布局、泳道顶标净空与走廊路由原则。
- `skills/flow-atlas/README.md`：更新特性、目录结构与一键试用命令。
- `skills/flow-atlas/evals/cases.yaml`：补充自动布局与一键流水线评估用例。
- `skills/flow-atlas/examples/order-payment-flow.spec.json`：显式声明 `meta.mode: "deep"`。
- `skills/flow-atlas/examples/order-payment-flow.logical.spec.json`：新增无坐标 `standard` 逻辑拓扑示例。
- `skills/flow-atlas/tests/test_flow_atlas.py`：新增并更新契约、校验、跨平台 Chrome/CDP、自动布局与一键流水线端到端测试。

## Validation

- 应用前：`git apply --check --recount skills/flow-atlas/patches/20261210-155500-perf-pipeline-and-autolayout/change.patch`
- 应用后：
  - `git diff --check -- skills/flow-atlas/SKILL.md skills/flow-atlas/README.md skills/flow-atlas/references skills/flow-atlas/scripts skills/flow-atlas/examples skills/flow-atlas/evals skills/flow-atlas/tests`
  - `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
  - `python3 -m unittest discover -s tests -p 'test_*.py' -v`
  - `make check-names && make check-style`
