# workspace 多仓 worktree 协议

所有 direct / OpenSpec 代码路径共用。worktree 指 git worktree，不是普通目录复制。

## 根与身份

```text
workspace/
├── tasks/
├── openspec/
└── worktrees/<task-id>/<repo-id>/
```

source checkout 可在 workspace 内外；workspace 本身也可以是项目仓库。分支统一为 `task/<task-id>`，每个修改仓一个 worktree；`<task-id>` 也接受子任务路径 `<parent>/subtasks/<child>`，映射为目录 `worktrees/<parent>--<child>/<repo-id>/` 与分支 `task/<parent>--<child>`，避免跨父任务同名子任务撞车与 git 分支前缀冲突。repo_id 只在一个任务内唯一，task_id 在历史任务间也要避免误撞。

## 唯一准备入口

```bash
python3 <taskflow>/scripts/prepare_worktree.py <workspace> <task-id> <repo-id> <source-repo> [--base <ref>] [--fetch] [--integrate <ref> ...] [--run-setup] [--json]
```

脚本行为：

- 校验 task / repo id，解析 source git root，默认基线为有效 origin/HEAD，否则 HEAD；恢复时沿用登记的 base。默认不联网，传 `--fetch` 才更新源仓的远端引用（不动源仓 checkout），失败返回退出码 7。
- 返回 `base_commit`（任务分支的分叉点）、`remote_behind`（远端比任务分支多出的提交数；无远端引用为 null，未 `--fetch` 时只反映上次拉取）、`source_head_matches_base`（为 false 时源仓 checkout 不是任务基线，以 worktree 代码为准）。首次创建与 verify 前传 `--fetch`。
- 新建幂等；已存在且干净的 worktree 核对 source、branch、common git dir 后恢复。
- 未登记分支已存在、repo_id 指向其他 source、branch 不匹配时拒绝，不静默复用旧任务。
- 脏 worktree 返回非 0 并保留现场；不得 stash / reset / 覆盖用户改动。
- 注册表写 `worktrees/<task-id>/registry.json`，含 source、worktree、branch、base、base_commit，供 resume 和崩溃恢复核对。
- worktree 位于 source 内部时才把对应顶层目录写 `.git/info/exclude`。

把脚本返回信息写 TASK「涉及仓库」。实现者只拿对应 worktree 绝对路径；OpenSpec 命令仍在 workspace 运行。

## 修改、提交与恢复

- 代码、项目文档、测试和提交都在 worktree；任务台账和 OpenSpec 在 workspace。
- 源 checkout 当前分支与用户已有改动保持原样。需要以未提交改动为输入时先显式记录并获用户认可，不自动复制。
- 编排者按连贯增量提交到 `task/<task-id>`；不 push、不合默认分支、不自动删除 worktree。
- resume 重跑脚本；若脚本在 worktree 新建后、注册前中断，路径 + source + branch 可安全证明身份时恢复注册，否则停。
- 非 git 目录或用户明确要求就地修改才可例外，写 decisions 和证据；不能据此把例外扩散到其他修改仓。

## 清理入口

```bash
python3 <taskflow>/scripts/cleanup_worktree.py <workspace> <task-id> [repo-id] [--delete-branch [--merged-into <ref>]] [--json]
```

- 仅在分支已合入或获用户明确撤场确认后调用；严禁对脏 worktree 强删（有未提交改动返回非 0 并保留现场）。
- 自动按序执行：`git worktree remove` → 源仓 `git worktree prune` → 可选 `--delete-branch`（先 `git branch -d`；若源仓主工作区未切/未推进本地 `HEAD` 而是经临时集成 worktree 推到远端分支，传 `--merged-into origin/<target>` 并在通过 `git merge-base --is-ancestor` 校验后删除）→ 更新或删除 `registry.json` → 父目录 `worktrees/<task-id>/` 为空时 `rmdir`（含未知文件时保留父目录并汇报）。
- 避免裸跑 `git worktree remove` 遗留 `registry.json` 与空壳 `<task-id>/` 目录，也兼容清理手工 `git worktree add` 建出的无 `registry.json` 目录或目录已被误删后的源仓注册残留。

## 依赖串联、父级集成与环境引导

- **依赖子任务基线**：同仓子任务依赖前序未合入子任务代码时，显式传 `--base task/<parent>--<dep-child>` 创建工作树。
- **父级多子任务同仓集成**：父任务进入 `verify` 时传入 `<parent>/integration` 与多个 `--integrate <branch>`，脚本在 `worktrees/<parent>--integration/<repo-id>/` 的独立分支 `task/<parent>--integration` 上按序 `--no-ff` 合并（已合入祖先自动跳过）；遇冲突立即 `git merge --abort` 并返回非 0 及冲突文件清单，绝不触碰源仓与默认分支。
- **未跟踪环境与重依赖与项目自举钩子**：新建 worktree 不包含源仓 gitignored 的 `.env`、`node_modules`、`.venv` 或构建缓存。项目可提供约定钩子 `.agents/worktree-setup.sh` 或 `scripts/worktree-setup.sh` 固化轻量依赖安装（如 `uv sync --frozen`、`pnpm install --frozen-lockfile`）、只读 vendor 共享与 `.env.example` 引导（避免直接软链源仓 `node_modules` 导致路径解析异常）。`prepare_worktree.py` 默认只探测并返回 `setup_script`（`setup_status: "available"`），传 `--run-setup` 时在 worktree 根执行并注入 `WORKTREE_PATH`、`SOURCE_REPO`、`TASK_ID`、`REPO_ID`、`WORKTREE_BRANCH`；脚本失败返回退出码 6 并保留已登记 worktree 现场。无钩子时运行测试前检查缺口并按项目标准命令初始化，不自动复制源仓未提交改动，也不污染源仓。
