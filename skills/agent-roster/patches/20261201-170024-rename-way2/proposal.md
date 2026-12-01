# agent-roster 改名与引用同步（way2*）

- target: skills/agent-roster
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

同步入站引用：way-to-cr -> way2cr。

## Files

- `skills/agent-roster/evals/cases.yaml`
- `skills/agent-roster/references/flow-context.md`
- `skills/agent-roster/references/flow-stages.md`
- `skills/agent-roster/references/flow-tracks.md`
- `skills/agent-roster/references/flow.md`
- `skills/agent-roster/tests/gate_lines.txt`
- `skills/agent-roster/tests/test_flow_contract.py`

## Validation

- `python3 -m unittest discover -s skills/agent-roster/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
