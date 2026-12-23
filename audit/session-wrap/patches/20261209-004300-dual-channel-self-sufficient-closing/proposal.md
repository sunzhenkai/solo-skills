# 加固双通道拍板自足尾句与上下文压缩后复核门禁

- target: skills/session-wrap
- mode: update
- patch: 20261209-004300-dual-channel-self-sufficient-closing
- risk: medium
- status: proposed

## Intent

解决 `session-wrap` 第一轮双通道拍板中两类失效：
1. 正文末尾习惯写「请在下方选择……」等依赖控件渲染的空引语，一旦结构化提问工具漏发或当前端未触发，正文缺少可直接回复的收束提示。
2. 只读排查中途触发上下文压缩（compaction）后，模型输出完长正文容易自然收束并遗漏同轮提问工具调用。

本轮更新在 `SKILL.md` 与 `references/plan-synthesis.md` 补充正向约束：双通道正文一律保留不依赖控件的自足收束尾句，并在排查途中发生上下文压缩时要求发清单前先复核同轮调用提问工具；同步在 `tests/test_session_wrap_contract.py` 补齐守卫测试。

非目标：不改动 frontmatter、完成度门禁、授权隔离原则、目录布局或自进化结构。

## Conflict check

none。保留现有双通道核心措辞与全部既有契约断言；`SKILL.md` 增量约 120 字节，仍远低于 8192 字节上限；仓内仅 `session-wrap` 维护双通道细则，无跨 Skill 冲突引用。

## Rationale

- 将「自足尾句」从无工具分支扩展到双通道主分支，可在不重复展开选项的前提下，保证正文独立可回复。
- 针对上下文压缩这一已复现的真实漏调触发场景补充复核门禁，降低长会话收尾时同轮漏发提问工具的概率。
- 新增契约测试断言正向行为句，避免后续精简文案时再次丢失该约束。

## Files

- `skills/session-wrap/SKILL.md`：更新「双通道拍板」一条，加入自足尾句与上下文压缩后复核同轮调用提问工具的要求
- `skills/session-wrap/references/plan-synthesis.md`：同步细化「双通道协作」规则、在第一轮示例 C 补入自足尾句，并在反例补充「请在下方选择：」类控件依赖空引语
- `skills/session-wrap/tests/test_session_wrap_contract.py`：新增契约测试覆盖自足尾句、示例 C 与压缩复核规则

## Validation

- 应用前：在仓库根执行 `git apply --check --recount skills/session-wrap/patches/20261209-004300-dual-channel-self-sufficient-closing/change.patch`
- 应用后：执行 `git diff --check -- skills/session-wrap/SKILL.md skills/session-wrap/references/plan-synthesis.md skills/session-wrap/tests/test_session_wrap_contract.py`、`python3 -m unittest discover -s skills/session-wrap/tests -p 'test_*.py'`、`python3 -m unittest discover -s tests -p 'test_*.py'`、`make check-names`、`make check-style`
