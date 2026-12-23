# 优化 commit-push 上下文收集与 diff 抽样阈值

- target: skills/commit-push
- mode: update
- patch: 20261201-163347-fast-context-and-diff-cap
- risk: medium
- status: proposed

## Intent

消除 `commit-push` 执行时的冗余轮次：
1. 将首轮上下文收集改为一条内联只读 `git` 命令（不依赖外部脚本路径），一次拿齐分支/upstream/ahead-behind、变更状态、近期 commit 风格、`diff --stat` 与 `grepom` 可用性。
2. 为「小改动」增加总变更 `≤200 行` 上限；超限时直接进入大改动抽样路径（按 `stat` 优先跳过测试与生成文件，仅对核心逻辑文件跑 `git diff HEAD -U1 -- <paths>`），避免全量 diff 截断导致多轮分段读取。
3. 当全部目标文件均已暂存且无 unstaged/untracked 文件时，跳过重复的 `git add` 直接 `git commit`。
4. 同步补齐 `scripts/commit_push_context.sh --summary` 的 `grepom`、`untracked`、`recent commits` 与 `diffstat` 输出，并在 `references/conflicts.md` 补充脚本不可达时的内联回退命令。

## Conflict check

none（不改变安全默认、密钥扫描与默认分支/共享远程推送确认门禁）

## Rationale

真实执行中，受限环境可能无法直接执行 `~/.agents/skills/...` 下的辅助脚本，且仅按文件数 `≤15` 判断小改动会在单次变更行数较多时触发全量 diff 截断与多轮读取。将首轮收集内联化并增加行数上限，可在保留全部安全与拆分闸门的前提下显著减少交互轮次。

## Files

- `skills/commit-push/SKILL.md`
- `skills/commit-push/references/conflicts.md`
- `skills/commit-push/scripts/commit_push_context.sh`
- `skills/commit-push/tests/test_commit_push_contract.py`

## Validation

- `git apply --check --recount skills/commit-push/patches/20261201-163347-fast-context-and-diff-cap/change.patch`
- `git diff --check`（仅针对修改的生产文件）
- `make check-names`
- `make check-style`
- `python3 -m unittest discover -s skills/commit-push/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
