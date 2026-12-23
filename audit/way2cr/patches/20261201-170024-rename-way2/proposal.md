# way2cr 改名与引用同步（way2*）

- target: skills/way2cr
- mode: update
- patch: 20261201-170024-rename-way2
- risk: low
- status: applied

## Intent

将 way-to-cr 改名为 way2cr，统一 way2* 命名并更新脚本、参考文档、evals 与契约测试。

## Files

- `skills/way2cr/SKILL.md`
- `skills/way2cr/evals/README.md`
- `skills/way2cr/evals/cases.yaml`
- `skills/way2cr/examples/README.md`
- `skills/way2cr/experience/README.md`
- `skills/way2cr/experience/failures/.gitkeep`
- `skills/way2cr/experience/patterns/.gitkeep`
- `skills/way2cr/experience/successes/.gitkeep`
- `skills/way2cr/patches/20260820-010341-copy-code-review/change.patch`
- `skills/way2cr/patches/20260820-010341-copy-code-review/proposal.md`
- `skills/way2cr/patches/20260820-010341-copy-code-review/result.md`
- `skills/way2cr/patches/20261016-114928-self-upgrade/change.patch`
- `skills/way2cr/patches/20261016-114928-self-upgrade/proposal.md`
- `skills/way2cr/patches/20261016-114928-self-upgrade/result.md`
- `skills/way2cr/patches/20261016-122203-ocr-v1-12/change.patch`
- `skills/way2cr/patches/20261016-122203-ocr-v1-12/proposal.md`
- `skills/way2cr/patches/20261016-122203-ocr-v1-12/result.md`
- `skills/way2cr/patches/20261016-141542-provider-model/change.patch`
- `skills/way2cr/patches/20261016-141542-provider-model/proposal.md`
- `skills/way2cr/patches/20261016-141542-provider-model/result.md`
- `skills/way2cr/patches/20261118-014613-description-trim/change.patch`
- `skills/way2cr/patches/20261118-014613-description-trim/proposal.md`
- `skills/way2cr/patches/20261118-014613-description-trim/result.md`
- `skills/way2cr/patches/20261123-200600-trim-and-rbr-boundary/change.patch`
- `skills/way2cr/patches/20261123-200600-trim-and-rbr-boundary/proposal.md`
- `skills/way2cr/patches/20261123-200600-trim-and-rbr-boundary/result.md`
- `skills/way2cr/patches/20261127-164500-rename-multi-engine/change.patch`
- `skills/way2cr/patches/20261127-164500-rename-multi-engine/proposal.md`
- `skills/way2cr/patches/20261127-164500-rename-multi-engine/result.md`
- `skills/way2cr/patches/20261128-185000-rename-skills/change.patch`
- `skills/way2cr/patches/20261128-185000-rename-skills/proposal.md`
- `skills/way2cr/patches/20261128-185000-rename-skills/result.md`
- `skills/way2cr/references/builtin-review.md`
- `skills/way2cr/references/delegate-mode.md`
- `skills/way2cr/references/external-agents.md`
- `skills/way2cr/references/mr-mode.md`
- `skills/way2cr/references/ocr-mode.md`
- `skills/way2cr/scripts/reviewctl.py`
- `skills/way2cr/tests/test_reviewctl.py`
- `skills/way2cr/tests/test_skill_contract.py`

## Validation

- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
