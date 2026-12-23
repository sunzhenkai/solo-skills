# intent：目标、约束与完成判据

## 目的
先对齐要干嘛、输出什么、怎样算完成，并钉死可检查的 `criterion` 与任务边界。详细代码摸底属于 [explore.md](explore.md)，不在意图阶段全仓扫描。

## 进入条件
新根任务初始化；`context/current.md` 意图确认状态缺失、`pending` 或 `assumed`；`criterion` 为空或不可检查；用户变更目标/判据；或新证据推翻当前理解（即使 criterion 原文未变）。

## 跳过条件
resume 已有 `confirmed` 意图且未失效，沿用不重做；子任务继承父意图与 ROADMAP 自己那一行，不重新确认（超出子判据才回 intent）；纯问答直接回答，不建任务。

## 所需输入
用户原话与纠偏、已有 `TASK.md` / `context/current.md`、workspace 与目标项目说明、消除意图歧义所需的最小一手代码或配置。

## 执行方法
1. **注意任务边界与读资料顺序**：先推词义，再确定改动边界；默认只覆盖目标加它的直接依赖，不把“顺便优化”扩进任务。读资料的顺序是用户原话与纠偏 → 已有 TASK / intent → workspace 与目标项目说明 → 必要代码或配置；能从一手资料查到的不问，详细全仓探索留给 explore。
2. **先定做多少**：原话已说清改什么、怎么算完成时只读必要目标处，给 1–3 句复述并写 criterion；human 仍需明确确认，不因信息完整而省略。低风险任务（含单一明确小改，条件见 [confirm-protocol.md](confirm-protocol.md)「停点」）先只读摸清改点，首轮同步给出最小计划，用户一次确认即同时落定意图与 PLAN 实施确认。
3. **形成当前最佳理解**：用“把什么现状变成什么可观察结果”说清目标。原话存在多种合理解释、关键依据是低把握假设或结果仍无法具体描述时，只读一个最能区分不同理解的现状、已有产物或实例，再更新理解与证据；这里只消除意图歧义，技术摸底仍归 explore。criterion 必须可检查；性能写样本 / 指标，观感写参照与验收方式，不能用“高质量”代替。
4. **面向用户复述**：按 [user-report.md](user-report.md) 精简复述具体完成结果与一个边界反例（只校准理解，用户“不做”仍以原话为准）；决定与假设落盘、不逐字段打印。需纠偏时明确邀请纠正，不把它当成每个普通步骤的固定尾问。
5. **落盘与确认状态**：将结构化意图写 `context/current.md`（新根任务先记 `- 确认状态：pending`）。human 对新意图或变更一律按 [confirm-protocol.md](confirm-protocol.md) 停，明确确认后改记 confirmed 才进入后续 plan / execute（assumed 在 human 下补确认）；goal 复述后记 `not-required` 并按确认协议审阅；子任务继承父意图记 `not-required`。难逆或危险动作本身仍在执行前按 [user-report.md](user-report.md) 停，意图审阅不构成授权。
6. **写入 criterion**：criterion 原文写 TASK，当前最小步骤由 [plan.md](plan.md) 负责；意图或 criterion 变化时先把确认状态改回 pending（用 `task_state.py update --criterion` 改非空 criterion 时脚本自动重置意图与 PLAN 确认，因此先更新 criterion 再请用户确认）。

## 覆盖清单
- 要干嘛：<目标>；为什么：<原因>
- 怎么干：<当前方法或计划指针，不提前展开详细步骤>
- 输出什么：<交付物与落点>；做完的样子：<可检查标准>
- 上下文：<现状、约束、已有工作与证据指针>
- 不做：<用户原话中的限制>
- 我的假设：<假设与把握高低>
- 我的决定：<决定与一句理由；没有写“无”>
- 需要你提供的：<只限真阻塞；没有写“无”>

内部自查与 `context/current.md` 的结构化意图使用以上字段，不对用户逐项打印。宽泛目标保持宽泛；“不做”只来自用户原话，自加限制写入假设；详细实现步骤由 plan 负责。

## 产出
`context/current.md` 中的结构化意图与确认状态、`TASK.md` 中的可检查 `criterion` 原文；仅做 `taskrail intent` 且无任务目录时只在对话里给出复述，不建执行分支。

## 完成门
`criterion` 非空且可检查；`context/current.md` 已落结构化意图，且确认状态满足当前 `confirm_mode`（`human` 为 `confirmed`，`goal` 或子任务继承为 `not-required`）。

## 退出与重入
返回 router 进入 plan（或按需 explore / diagnose / grill）。用户指出错误先回一手资料重查（方向不对或漏项时按 `anti-lazy` 走纠偏重启：先声明旧假设或旧改动中作废的部分，并全量重扫同类遗漏），只改受影响结论并给出处；同一错误不重犯。多轮对不上时并排两种理解和各自证据；仍缺只有用户知道的信息才真阻塞。中途变更按 [contract.md](contract.md)「意图与认知变更」：更新 criterion、标旧认知 refuted / superseded，只使受影响产物失效。
