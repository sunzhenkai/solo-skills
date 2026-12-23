# Tighten uses[config] contract, default diagramType, and add modal runtime checks

- target: skills/flow-atlas
- mode: update
- patch: 20261218-152500-mirror-contract-and-modal-checks
- risk: medium
- status: proposed

## Intent

Align `flow-atlas` local spec validation and layout with strict 1D flow importers, catch modal-overflowing packed tokens statically, and provide an opt-in browser modal/tab acceptance check:

1. `validate_flow.py`: require `flow[].uses[kind="config"].ref` to reference a top-level `configs{}` key by default (with `--allow-concept-config-ref` opt-in for legacy specs); emit a warning when `flow[].text` or `uses[].note` contains a non-CJK non-whitespace run of >= 44 characters (excluding URLs and plain file paths).
2. `layout_flow.py`: default `meta.diagramType = "flow"` when omitted while preserving explicit values.
3. `verify_html.py` & `build_atlas.py`: add `--check-modals` (Playwright and Chrome CDP) to open 1 mainline node modal and the first `logicExplainers` tab, verifying zero runtime errors and no horizontal container overflow.
4. Update `SKILL.md`, `references/spec-schema.md`, and `tests/test_flow_atlas.py` accordingly.

Non-goals: changing canvas geometry rules, altering default HTML template styling, or breaking legacy specs when `--allow-concept-config-ref` is passed.

## Conflict check

none — preserves existing CLI flags, default `build_atlas.py` exit codes, and `SKILL.md` <= 8KB budget; opt-in `--allow-concept-config-ref` preserves compatibility for legacy specs that pointed `uses[config]` at `concepts[cat=config]` IDs.

## Rationale

When `validate_flow.py` accepted concept IDs for `uses[kind="config"].ref`, specs passed local validation cleanly yet failed downstream 1D flow importers with dangling config references. Similarly, packed non-breaking macro tokens and modal tab runtime issues were only discovered through ad-hoc browser scripts. Catching both deterministically in `validate_flow.py` and `verify_html.py --check-modals` eliminates multi-round rework.

## Files

- `skills/flow-atlas/scripts/validate_flow.py` — strict `uses[kind="config"].ref` check with `--allow-concept-config-ref`, plus long non-breaking token warning.
- `skills/flow-atlas/scripts/layout_flow.py` — set default `meta.diagramType = "flow"`.
- `skills/flow-atlas/scripts/verify_html.py` — add `--check-modals` runtime check for Playwright and Chrome CDP.
- `skills/flow-atlas/scripts/build_atlas.py` — forward `--allow-concept-config-ref` and `--check-modals`.
- `skills/flow-atlas/references/spec-schema.md` — document `meta.diagramType` and strict `uses[kind="config"].ref`.
- `skills/flow-atlas/SKILL.md` — document `--check-modals` and `--allow-concept-config-ref` options concisely.
- `skills/flow-atlas/tests/test_flow_atlas.py` — add contract and runtime modal tests.

## Validation

- `git apply --check --recount skills/flow-atlas/patches/20261218-152500-mirror-contract-and-modal-checks/change.patch`
- `git diff --check -- skills/flow-atlas`
- `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
