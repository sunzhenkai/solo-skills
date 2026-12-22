# Result

- target: skills/flow-atlas
- mode: update
- patch: 20261219-114000-stage-detail-cards
- risk: medium
- status: applied
- applied-at: 2026-12-19T11:45:00+08:00

## Validation

- `git apply --check --recount`: pass
- `git diff --check -- skills/flow-atlas`: pass
- target tests: `python3 -m unittest discover -s skills/flow-atlas/tests -p 'test_*.py' -v` (21/21 OK); `python3 -m unittest discover -s tests -p 'test_*.py'` (23/23 OK); `make check-names` (pass); `make check-style` (pass, 0 warnings)
- e2e runtime check: `build_atlas.py --check-modals` + Playwright verification on a 5-stage deep spec (5 clickable `.lane-badge`, 5 `.spine-detail-btn`, stage overview card + 4-tab stage modal + entity tab rendering, 0 console/page errors)
- privacy check: pass (`test_open_source_docs_are_domain_agnostic` + `make check-names`)
- mode check: pass (`update` mode only; backward-compatible for minimal `{id, label}` lanes)

## Notes

`has_lane_detail(lane)` conditionally widens `lane_badge_rect(lane)` by 24px and renders the circular `i` badge and spine `详情 ↗` button only when optional stage-detail fields (`plain`, `inputs`, `outputs`, `flow`, `pseudocode`, `details`, `source`, `stageCode`, `subtitle`) are present, preserving exact geometry for legacy specs.
