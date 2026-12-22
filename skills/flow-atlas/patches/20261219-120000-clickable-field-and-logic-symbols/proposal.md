# Make entity field tables, dotted aliases, and logic explainer tables clickable

- target: skills/flow-atlas
- mode: update
- patch: 20261219-120000-clickable-field-and-logic-symbols
- risk: low
- status: proposed

## Intent

Ensure concept and enum symbols are clickable everywhere users inspect data contracts:

1. `assets/canvas_template.html` (`registerAliasTokens`): when a concept `alias` contains a dotted path (e.g. `SourceInfo.SourceType`, `ResponseInfo.CrType`, `UrlInfo.ClickMode`), also register its trailing identifier segment (`SourceType`, `CrType`, `ClickMode`) when `>= 3` chars and not in `STOP_ALIAS`, without overriding primary symbols.
2. `assets/canvas_template.html` (`renderEntityFieldsHtml`): run `linkifyText()` on both the field-name column (`f[0]`) and field-type column (`f[1]`) in addition to the description column (`f[2]`), so referencing enum/entity names in field tables opens the corresponding concept modal on click.
3. `assets/canvas_template.html` (`initLogicModal` + `linkifyDomContainer`): post-process text nodes inside rendered `logicExplainers` panels (`.l-tldr`, `.l-step-b`, `.l-demo-h`, `.l-table td`, `.l-box`, `.l-myth-*`, skipping `<button>`, `<pre>`, and `.cfg-fold`) so symbols in logic tables and inline code are clickable and navigate directly to the target concept/node modal.
4. `tests/test_flow_atlas.py`: add assertions covering dotted-alias tail registration, clickable entity field columns, and logic modal symbol linkification.

Non-goals: altering layout geometry, validation rules, or external dependencies.

## Conflict check

none — builds cleanly on top of `20261219-114000-stage-detail-cards`; purely additive symbol-click ergonomics with zero breaking changes.

## Rationale

Entity field tables previously escaped column 0 (field name) and column 1 (field type) with `escHtml`, `logicExplainers` panels mounted static HTML without symbol linkification, and dotted aliases like `SourceInfo.SourceType` failed to match bare `SourceType` references in prose. Fixing all three makes every enum/entity symbol clickable across modals, field tables, and logic explainers.

## Files

- `skills/flow-atlas/assets/canvas_template.html` — dotted alias tail registration, linkified entity field name/type columns, and `linkifyDomContainer()` in `initLogicModal()`.
- `skills/flow-atlas/tests/test_flow_atlas.py` — verify rendered HTML includes dotted tail alias registration, linkified field columns, and logic modal symbol linking.

## Validation

- `git apply --check --recount skills/flow-atlas/patches/20261219-120000-clickable-field-and-logic-symbols/change.patch`
- `git diff --check -- skills/flow-atlas`
- `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
- `make check-names && make check-style`
