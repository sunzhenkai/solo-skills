# 内置代码审查（builtin 模式）

零额外依赖的日常首选方案：默认由独立只读上下文基于 Git diff、跨文件源码与项目底线文件执行高信噪比代码审查，并在结束后回到主流程第 4 步统一分级与输出。

## 1. 默认隔离视角与证伪立场

- **默认隔离策略**：环境支持只读 subagent 时，默认派干净上下文的只读 subagent 执行本清单——尤其是当前会话刚刚写完这批代码、或处于 MR/PR 模式时；不支持 subagent 时建议新开一个干净会话。仅在用户明确要求就地直审时才在当前上下文执行，且严格以 diff 与源码证据为准，不沿用记忆中的实现意图。
- **证伪立场**：默认将变更视为待证伪方案，主动寻找与 MR 说明、代码注释、兜底声明相矛盾的源码反例，而非顺着 diff 复述其合理性。
- **隔离最小输入**：只向 subagent 传递仓库路径、diff 范围、`reviewable_files`、底线文件及 MR 描述/论据清单与既有讨论摘要，不透传本会话的编码推理过程。
- **一轮审查只做一遍**：subagent 负责第 2–5 节的完整审查；主流程等它交回，期间只跑 `test-mr`（见 `mr-mode.md` 第 8 步），不同时另审一遍。subagent 失败或没有交回可用结果时，主流程接手完成剩余部分。

## 2. 读取项目底线与上下文

1. 根据主流程第 1 步 `reviewctl preview` 返回的 `guidelines`（如 `AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`CONTRIBUTING.md`），先完整读取其中的代码规范、并发/资源/安全红线与禁止写法，作为本轮最高优先级检查项。`range` / MR 模式按被审版本列出，用 `git show <to>:<path>` 读取，不读本地工作区的同名文件。
2. 若仓库根目录没有任何底线文件，可在报告结尾附一句轻量建议（例如“可在仓库根目录放一份极简 `AGENTS.md`，写 5–10 条并发、资源释放或安全底线，后续审查会自动对齐”），不要强行代写。

## 3. 纯只读获取 Diff

所有 Git 命令必须带 `--no-pager --no-ext-diff --no-textconv --no-color`，禁止修改工作区：

```bash
# default-branch / range / MR 模式（使用 preview 返回的 merge_base 与 to）
git --no-pager diff --no-ext-diff --no-textconv --no-color <merge_base>..<to> -- "<path>"

# commit 模式
git --no-pager show --no-ext-diff --no-textconv --no-color <commit> -- "<path>"

# uncommitted 模式（tracked）
git --no-pager diff --no-ext-diff --no-textconv --no-color HEAD -- "<path>"

# uncommitted 模式（untracked 新文件）
# 直接读取文件内容
```

大 diff 可配合 `--output=/tmp/way2cr-<key>-diff.patch` 写到仓库外阅读后删除。MR 模式下若只读 subagent 无 shell/git 执行权限，直接传入 `reviewctl prepare-mr --export-dir <dir>` 导出的 `diff.patch` 与 `files/` 只读快照，审完清理该临时目录。对高风险改动文件，按需读取完整函数、调用方与对应测试以确认上下文。

## 4. 跨文件核验与论据证伪（强制步骤）

审查不止步于 diff 表面，必须跳出 diff 读取相关源码完成以下三项核验（每项记录真实 `file:line`）：

1. **MR 描述 / Review Guide / 关键注释论据证伪**：提取 MR 描述、Review Guide、commit message 与 diff 关键注释中的兜底声明与前提假设（如「已有某监控指标/告警持续覆盖」「仅启动期发生」「上游已校验或保证非空」「仅冷路径调用」「不会并发访问」），用只读方式定位到 **diff 之外** 的真实定义、写入点、调用方或配置加载处逐条核验。源码行为与声明不符或缺乏运行期保障时，直接记录为有效 finding，不采信文字描述。
2. **跨文件状态生命周期与运行期退化核验**：凡 diff 引入进程级一次性标志（如 `Once`、原子布尔、全局标记）、本地缓存、限频/采样/抑制开关、状态机等跨调用持久化状态，必须反查对应数据、配置或依赖在**运行期**的全部写入、刷新、清空、重载与恢复路径，评估长期运行下的状态退化风险（如配置动态刷新或清空后一次性抑制永久静默、错误态无法自愈）。
3. **MR 未提及的影响面核验**：声明成立只说明改动做到了它说的事，还须反向核查它未说明的影响。
   - **共享定义的全部使用方**：类型、字段、函数或序列化结构有改动时，用 `git grep` 列出全部使用方，逐个核对行为变化（超过 10 处时优先核查对外入口、鉴权边界与序列化出参）；新增出参字段时，查每个会返回它的入口，确认仅持有该入口权限的调用方是否因此读到原本读不到的数据。
   - **放宽后的异常输入**：解析、校验或错误处理被放宽或新增兼容分支时，用错误体、缺字段、`null`、空对象对照基线；原先报错、现在静默成功的，记为 finding。

## 5. 七维审查清单

逐个审阅 `reviewable_files`（发现一个问题后继续审完所有文件，不提前停止）：

1. **正确性与边界条件**：空值/零值/越界、状态机漏分支、时区与精度、编码/字符集、幂等性；重点检查**不可逆状态变更与前置守卫顺序**（如 CAS、一次性置位、配额扣减、消息/令牌消费是否早于判空、前置校验或早退分支，防止依赖未就绪时烧掉状态），以及持久化状态在运行期刷新/清空/恢复后的状态机退化。
2. **并发与资源释放**：锁粒度与死锁、竞态条件、goroutine/线程/连接/文件句柄/定时器泄漏、取消与超时传播。
3. **安全与认证/密钥**：注入（SQL/命令/路径穿越/XSS）、越权与鉴权缺失、硬编码密钥或敏感信息进日志。
4. **数据一致性与接口兼容**：事务边界、部分失败回滚、Schema/API 破坏性变更、向后兼容。
5. **错误处理与可观测性**：吞错、错误类型/错误码丢失、重试风暴、降级策略缺失；检查**告警/日志降频、采样与抑制的信号丢失风险**（区分永久一次性抑制与时间窗口/键维度限频，评估运行期异常永久静默），以及**聚合/首条触发日志的 oncall 归因语义**（附带的模块、键、调用方等上下文字段是否把“首个触发方”伪装为全局唯一来源，或出现空字段/失真标识误导排查）。
6. **测试覆盖**：核心分支与回归场景是否有对应测试，断言是否真实有效（非空壳测试）；警惕单测使用 `nil` 或简化 mock 依赖绕过真实初始化或前置守卫顺序，将退化路径测成“通过”而掩盖生产缺陷。
7. **项目底线与依赖发布卫生**：是否违反 `AGENTS.md` / `CLAUDE.md` 中声明的团队/个人底线；检查 `go.mod` / `package.json` 等依赖清单是否误 pin 未合入的 pre-release / 测试 tag（如 `v0.0.0-...`、`-rc`、`-alpha`、临时分支 tag 或本地 `replace`）。

## 6. 逐条复核、过滤、`No findings.` 门禁与输出组装

subagent 交回的是**候选**。主流程汇总前逐条复核，独立读源码，不以候选自述为证据。候选为空时，从核验清单抽查至少 3 条（不足则全查），优先抽权限、数据与错误路径：打开所列 `file:line`，确认结论成立；有一条不成立就重核同类条目。

| 复核项 | 做法 | 未通过时 |
|---|---|---|
| 论断成立 | 候选里每个事实都对上审查版本的源码；涉及其他仓库（配置、部署、依赖）先 `fetch`，用远端 ref 取证 | 改正论断；核心论断不成立则删除 |
| 触发可达 | 复现，或追到真实调用方 / 配置取值 | P0/P1 降级，或标 `unconfirmed` 并写明缺哪项证据 |
| 非有意设计 | 对照 commit message、MR 描述、注释与既有讨论 | 删除；仍有实际风险则改为提问 |
| 建议相称 | 修复不高于仓库现有严谨程度，不为假想场景加抽象、配置或指标 | 换成最小改法，或只留问题描述 |

依据写入 `evidence.level`，`evidence.detail` 写复现命令与结果或 `file:line` 链路；P0/P1 必填：

- `reproduced`：在 `/tmp` 写最小探针跑出失效结果。脚本、解析、纯函数和错误分支优先用这种方式；探针只用假数据与本地桩，不访问真实服务，用完清理。
- `traced`：已沿调用链或配置确认触发条件可达。
- `unconfirmed`：现有权限或数据无法确认。

- **每条 finding 必须满足**：真实存在于本次改动范围内（或由本次改动触发的跨文件交互缺陷）、给出具体文件与行号（`start_line` / `end_line`）、说明具体触发条件与失效后果，并在有明确改法时给出最小修复建议。
- **高信噪比过滤（直接丢弃）**：纯个人风格/命名偏好/排版吹毛求疵、脱离本次改动的历史债、没有源码证据支撑的猜测。异常路径要问一句「单条失败是否中断整批」，参数与开关要核对每个取值是否真的生效。
- **`No findings.` 防浅扫门禁**：完成第 4 节跨文件调用链、运行期状态生命周期与 MR 论据核验后，才允许输出空 `comments`（`No findings.`）；未核验时不得宣称 `No findings.`。确认无 findings 时，必须在 `result.json` 的 `warnings` 数组中以 `[verified] <核验对象> (<file:line>)：<结论>` 列出本轮已核验的关键跨文件调用链与 MR 论据清单（自动渲染到 `review.md` / `render --format full` 的 `## Warnings`）；`save=no` 仅对话输出时，在 `summary` 之后附同一份简短核验清单。
- 组装为统一 result JSON 写入 `/tmp/way2cr-<key>-result.json`：

```json
{
  "engine": "builtin",
  "status": "complete",
  "session_id": "builtin-<YYYYMMDD-HHMMSS>",
  "llm": {"provider": "session", "model": "current-session"},
  "message": "builtin review: <n> finding(s) across <m> file(s)",
  "summary": {"files_reviewed": 0, "comments": 0},
  "comments": [
    {
      "path": "src/example.py",
      "start_line": 10,
      "end_line": 15,
      "priority": "P1",
      "category": "bug",
      "title": "一句话问题标题（可选，避免 summary 截断）",
      "content": "问题描述、触发条件与后果（一段说清）",
      "evidence": {"level": "traced", "detail": "src/caller.py:42 → src/example.py:10"},
      "existing_code": "原代码片段",
      "suggestion_code": "建议改法"
    }
  ],
  "warnings": []
}
```

## 7. 执行效率（速度约束）

- **先列证伪清单**：开审前一次性从 MR 描述、Review Guide 与关键注释提取全部兜底声明与前提假设清单，集中逐条证伪，避免边审边反复回查。
- **证据并行批量取**：同一轮并行发起多条只读 `git show` / `git grep`，一次取完整函数或整份文件；大 diff 先落 `/tmp/way2cr-<key>-diff.patch` 一次阅读，避免逐行串行拼凑。
- **核验范围按优先级收窄**：仅 P0/P1 候选追跨仓源码（依赖仓、模块缓存）；P3 先以 diff 内证据与单处定义判断，不为低影响项展开全链。跨仓源码先查工作区内已克隆的仓库（fetch 后读远端 ref），再查语言包缓存（如 `go env GOMODCACHE`），都没有才访问外网；同一来源连续失败两次就换来源，全部取不到时标 `unconfirmed` 并写明缺口。`No findings.` 仍须完成第 4 节完整核验。
- **慢执行体设超时**：复用 `/code-review`、外部 CLI 等易长耗时执行体时，限定待审文件范围并设置超时；超时即改用内置并行直审或少量并行 fork，不让单个后台任务拖住整轮。
- **按风险选引擎**：日常 MR 用 `builtin` 做 diff 级加关键调用点核验；改价、计费、资金、权限等高风险变更再升级到多引擎交叉。

## 8. 回到主流程

返回 `SKILL.md` 第 4 步：执行分级排序、过期复查、对话总结、可选落盘（`reviewctl write`）与 MR/PR 评论确认门。

MR/PR 模式且 `save=no` 时，保留 `/tmp/way2cr-<key>-result.json` 与 `/tmp/way2cr-<key>-meta.json`，到用户确认发布或放弃后再清理。需要 Markdown 文件时用 `render --format comment|full --output <file>` 或 `--raw-markdown`，默认输出是 JSON，不能直接重定向成正文。
