# 台账：workspace、绑定与恢复

写 TASK / INDEX 或绑定任务前读。目录与字段以 [contract.md](contract.md) 为准。

## workspace 解析

绑定由编排者自行判定，不拿记账问题问用户；按优先级选择，并一句话说出决定和理由：

1. 用户明确指定的 workspace 或当前会话已有绑定。
2. 从 cwd 向上找已有 `tasks/INDEX.md` 的 workspace。
3. 无上层 workspace 且位于独立 git 项目时，使用项目根。
4. 空目录首次使用时以 cwd 为 workspace。

确定后所有脚本显式传 workspace，不依赖隐式 cwd。workspace 持 `tasks/`、按需的 `openspec/` 和 `worktrees/`；项目 checkout 可在其内外。

## 绑定与新建

- 先读 INDEX；缺失或漂移时运行 `task_state.py rebuild-index <workspace>`。
- 同一件事恢复，无关事项新建；当前会话已绑定任务时，用户只说“继续”就恢复该绑定，拆过的任务按 ROADMAP 取下一就绪项；未绑定会话只有显式 `taskrail resume [task-id]` 才恢复，省略 task-id 时取最近更新任务。
- task id 用唯一 kebab-case；历史同名或 branch 冲突时加短后缀，不覆盖、不复用不明身份。
- 新建使用 `task_state.py init`；子任务只能由 [decompose.md](decompose.md) 用 `--parent` 创建。
- 是否把 tasks 纳入 git 由项目决定，不改 .gitignore。

## 原子更新与索引

TASK 更新、done 门和 INDEX 重建统一用 `scripts/task_state.py`。INDEX 是派生物，不手改状态；多会话写同一 workspace 时使用脚本锁，不靠“先读后写”碰运气。冷历史追加到 history，决定写 decisions，避免 TASK 无界增长。

多 worker 认领与释放使用：

```bash
python3 <taskrail>/scripts/task_state.py claim <workspace> <task-path> --owner <worker-id>
python3 <taskrail>/scripts/task_state.py release <workspace> <task-path> --owner <worker-id>
python3 <taskrail>/scripts/task_state.py release <workspace> <task-path> --force
```

`claim` 只接受 active 子任务；同一 owner 重入幂等。`--force` 只在确认对应 worker 已停止后使用，不按时间自动清理。

## 外部存储后端

任务状态可以存在文件以外的后端（如跨机器的任务服务）。后端负责存取与并发版本，**能不能进下一步仍由本 skill 的脚本判定**：

1. 将 `current_ref` 切到 `plan` / `execute`、修改非空 `criterion`、重开任务或把 `status` 置为 `done` 之前，把该任务连同父任务与直接子任务导出成临时快照根，结构与 [contract.md](contract.md) 相同：`<snapshot>/tasks/ongoing/<task-path>/`。
2. 对快照跑 `task_state.py update <snapshot> <task-path> ...`；`execution: openspec` 再跑 `check_handoff.py <snapshot> <task-path>`。
3. 都 exit 0 才用后端的版本锁写回，把更新后的 `TASK.md`（含 `invalidated_verify_sha256`）及输出的 `confirmations_reset` 列出的全部文档（含 `reviews/APPROVED.md`）一并写回；任一失败则后端状态保持不变，按报错补齐。
4. 快照用完即弃，后端是唯一状态源；`worktrees/` 与 `openspec/` 仍在真实 workspace。

后端没有导出能力时停在当前环节并说明缺口，不直接写入目标状态。

## resume / explain

1. 跑 `task_state.py reconcile <workspace> <task-path> [--repair] [--json]`。
2. 核对 workspace、TASK、ROADMAP / 子任务、worktree / driver 身份；已认领子任务留给原 worker，选择下一 frontier 项；冲突时停止代码写入，不 reset 或覆盖。
3. 只读热状态与当前 reference 所需产物；旧 `phase/tier/status` 按现有产物兼容理解，不映射回固定双流程。
4. `done` 未通过完整完成门禁（缺实测 SUMMARY、子任务未完、未决 `U-n` 或未闭合 `RF-n`）时，repair 回 active / close；子任务全 done 且父任务处于 `decompose` / `execute` / `null` 时转 verify（不覆盖主动重入 `intent` / `design` / `close` / `blocked`）；`execute` 态检测到批准失效（驳回 / `stale` / 指纹失配）或 PLAN 确认回 `pending` 时报错回路由（存量缺指纹记 `approval-unstamped` 告警）。`reconcile --repair` 保留认领，不自动释放。
5. explain 只读报告当前动作与理由、跳过 / 重入、子任务状态、worktree / driver 和下一动作。

归档任务先报告路径；用户明确 reopen 才按 [close.md](close.md) 搬回。

## 并发写入

多会话 / 多 agent 写同一 workspace 时遵循：

1. TASK 状态、done 门与 INDEX 更新只经 `scripts/task_state.py`（持 workspace 锁并原子替换）。
2. 父 TASK 与协调状态只由父编排者写；子 TASK 只由对应子编排者写；worker 只返摘要与证据，不并发改父文件。
3. `decisions.md` / `history.md` 追加前重读尾部与最大编号，发现新内容先合并；冲突认知用带日期的 `superseded` 关联。
4. 同任务同仓代码写操作串行，不同子任务或仓库才可并行；worktree 准备统一经 `prepare_worktree.py` 注册表与锁。
5. 遇部分写入、路径冲突或身份不明先跑 `reconcile`，不删除、不 reset、不用旧快照覆盖新文件。
