# Support interactive stage (lane) detail cards and modals

- target: skills/flow-atlas
- mode: update
- patch: 20261219-114000-stage-detail-cards
- risk: medium
- status: proposed

## Intent

Add first-class interactive stage (lane) detail cards and modals to `flow-atlas` so specs that enrich `lanes[]` with stage-level semantics (`stageCode`, `subtitle`, `plain`, `inputs`, `outputs`, `source`, `flow[]` with optional `nodeRef`, `pseudocode`, `details[]`) render clickable stage badges, spine detail buttons, bottom-right stage overview cards, and full 4-tab stage detail modals (detail / entities & storage / configs / enums) natively without hand-patched HTML shells:

1. `scripts/_geom.py`: add `has_lane_detail(lane)` helper and widen `lane_badge_rect(lane)` by 24px only when stage detail fields are present (preserving exact geometry for legacy specs without lane details).
2. `scripts/render_flow.py`: emit `.lane-box[data-lane-id]` and clickable `.lane-badge[data-lane-id]` (with circular `i` indicator when `has_lane_detail(lane)` is true), emit `.spine-detail-btn[data-open-lane]` (`详情 ↗`) on spine pills linked to detailed lanes (when width >= 200px), and format JSON inside `lanes[].flow[].sample.blocks[].code`.
3. `assets/canvas_template.html`: add stage detail CSS styles, update bottom hint text to mention clicking stages, fix mouseup drag-state reset / viewport-scoped focus click guard, and append the self-contained `initStageCards()` module (`showLaneOverviewCard`, `renderLaneModal`, `setupLaneModalTabs`, `renderStageFlowSection`, clickable `.lane-badge` / `[data-focus-lane]` / `.spine-detail-btn` bindings).
4. `scripts/validate_flow.py`: validate `lanes[].flow[]` (including optional `nodeRef` target existence and `uses[]` / `pseudocode` checks).
5. `references/spec-schema.md` & `SKILL.md`: document optional `lanes[]` stage-detail fields and `flow[].nodeRef`.
6. `tests/test_flow_atlas.py`: add unit tests covering lane detail rendering, `lane.flow[].nodeRef` validation, and backward compatibility for minimal lanes.

Non-goals: altering default layout geometry for specs without lane detail fields, adding company-specific strings or external dependencies, or changing CLI flags.

## Conflict check

none — completely backward-compatible: legacy specs with minimal `{id, label}` lanes keep identical `lane_badge_rect` widths and validation results; `SKILL.md` stays well under the 8KB style limit.

## Rationale

Re-compiling specs that already carry stage-level `plain`/`inputs`/`outputs`/`flow`/`pseudocode`/`details` on `lanes[]` previously lost the interactive stage-detail UI because `canvas_template.html` and `render_flow.py` ignored those fields and rendered static lane headers. Moving stage-detail rendering and validation directly into `flow-atlas` makes stage cards deterministic, testable, and reusable across all Flow Atlas diagrams.

## Files

- `skills/flow-atlas/scripts/_geom.py` — add `has_lane_detail(lane)` and conditional +24px width in `lane_badge_rect(lane)`.
- `skills/flow-atlas/scripts/render_flow.py` — render clickable `.lane-box`/`.lane-badge` (`i` badge) and `.spine-detail-btn` (`详情 ↗`), plus JSON formatting on `lanes[].flow[].sample`.
- `skills/flow-atlas/assets/canvas_template.html` — add stage-detail CSS, hint text, drag-reset guard, and `initStageCards()` interactive card/modal module.
- `skills/flow-atlas/scripts/validate_flow.py` — validate `lanes[].flow[]` (including `nodeRef`) and `lanes[].pseudocode`.
- `skills/flow-atlas/references/spec-schema.md` — document optional stage-detail fields on `lanes[]` and `nodeRef` on `flow[]`.
- `skills/flow-atlas/SKILL.md` — mention clickable stage detail cards concisely.
- `skills/flow-atlas/tests/test_flow_atlas.py` — add contract and render tests for stage detail cards and `nodeRef` validation.

## Validation

- `git apply --check --recount skills/flow-atlas/patches/20261219-114000-stage-detail-cards/change.patch`
- `git diff --check -- skills/flow-atlas`
- `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
