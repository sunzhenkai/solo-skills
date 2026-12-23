# 效率规则只留一处，并写入首批审查经验

- target: skills/way2cr
- mode: update
- patch: 20261223-135804-dedupe-rules-and-seed-experience
- risk: low
- status: proposed

## Intent

- `SKILL.md`「审查效率」与 `mr-mode.md` 第 7 步不再重复规则，统一指向 `builtin-review.md` 第 7 节。
- `experience/README.md` 说明如何记录每轮审查的结果计数。
- 写入三条脱敏经验：审查结论会随新提交过期、候选需要逐条复核、测试超时不等于回归。

非目标：不改变效率规则内容，不自动记录经验。

## Conflict check

none

## Rationale

同一规则写在三处时，改一处容易漏另外两处。`experience/` 目录此前是空的，审查中被推翻的结论没有留下可供后续改进使用的记录。

验效标准：改前效率规则有三处、经验 0 条 → 改后规则一处、经验三条，契约测试阻止重复 → 下次改进 way2cr 时能直接引用 `experience/` 中的计数。

## Files

- `skills/way2cr/SKILL.md`、`skills/way2cr/references/mr-mode.md`：删除重复规则，改为引用
- `skills/way2cr/experience/README.md`：结果计数说明
- `skills/way2cr/experience/patterns/`、`skills/way2cr/experience/failures/`：新增三条经验，删除 `.gitkeep`
- `skills/way2cr/tests/test_skill_contract.py`：去重断言

## Validation

- `git apply --check --recount`、`git diff --check`
- `python3 -m unittest discover -s skills/way2cr/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names check-style`
