# explore：建立可复用代码事实

## 目的
查清改点、调用链、依赖、约束和影响面，为后续路由提供证据。

## 进入条件
实现入口或现状不清、跨项目关系未知、旧证据失效，或 resume 发现事实冲突。

## 跳过条件
当前相关 commit 下已有覆盖本任务范围的事实与出处；明确小改只读目标处即可。

## 所需输入
目标、criterion、涉及仓库和已有 context/sources。

## 执行方法
1. 先读用户原话、workspace / 项目说明及目标代码仓根目录 `AGENTS.md` / `CLAUDE.md` 中声明的交付物与归档规范（如需求归档目录、测试基线口径）并同步纳入任务判据；项目有 `GLOSSARY.md`（或 `GLOSSARY-MAP.md`）时先对齐领域词汇，项目有 Atlas（默认 `docs/atlas/`）或既有知识库/wiki 时先读入口与相关页，再读目标模块与既有测试，扩大到直接依赖；不全仓扫描。证据层级与渐进加载可按 `project-explore` 执行，过期或冲突以当前源码为准。
2. 只读探索。面广可并行只读 worker，限定主题和范围。
3. 按任务基线读代码：先核对源仓 checkout 与基线（默认 `origin/HEAD`，已有 worktree 时用 worktree）是否同一 commit；不同就用 `git show <基线>:<路径>` 或在 worktree 里读，避免按旧代码下结论。
4. 结论标 confirmed / assumed，记录 source_repo、commit、文件:行或命令；原始输出落证据文件。
5. 复用未失效结果，不因跨会话重读。

## 产出
`context/current.md` 的有效事实摘要、`context/sources.md` 的证据索引；决定写 decisions.md。

## 完成门
当前要决定的入口、直接依赖、约束和未知均有证据或显式假设，足以选择下一 reference。

## 退出与重入
原因不明转 diagnose，关键取舍转 grill，契约变化转 design，多交付转 decompose，否则 plan / execute。相关 commit 或范围改变才重入受影响部分。

## 外部参照（按需）

方案依赖选型、外部集成或协议对接且本仓查不到成熟做法时做一次，其余跳过：

- 先检索再读**原文**（官方文档 / 标准 / 上游 Issue 或 PR / 成熟开源对应实现），最多两处，转述不算；来源冲突时官方与标准优先。
- 只追最影响步骤的那个做法；对上原文写「事实」附出处，打不开或只有转述写「假设」并标缺口，两处原文相反则同记事实、采纳其一并在 `decisions.md` 写理由。
