# 委派适配契约

本 skill 不绑定具体执行器。所有委派都表达成下面这组输入输出，默认由 `acpx` 实现；换执行器只改本文件，不改 `SKILL.md`。

## 契约

**输入**

| 字段 | 说明 |
| --- | --- |
| `endpoint` | Host + Agent Kind，如 `local/codex`。第一版只支持本机 |
| `model` | 本次使用的模型 id。调用方给出则原样传给执行器；未给出则省略，用 Endpoint 默认 |
| `prompt` | 交给受派方的完整任务描述，必须包含 Goal、Context、Constraints、Done when |
| `cwd` | 工作目录 |
| `permission` | `read-only`（默认）或 `write` |
| `handoff` | 期望产出落到哪个路径。只读委派下由发起方落盘 |
| `timeout` | 超时上限，超过即判 timeout 并终止 |

`prompt` 必须依次写明 **Goal**、**Context**、**Constraints**、**Done when**。Done when 用可检查条件覆盖使用者的每项明确要求；四项未齐时先补齐，再发起委派。

**输出**

| 字段 | 说明 |
| --- | --- |
| `status` | `completed` / `failed` / `timeout` |
| `summary` | 结果摘要文本 |
| `handoff_paths` | 实际写出的交接物路径 |
| `run_dir` | `~/.cache/agent-roster/runs/<run-id>/` |
| `handoff_paths` 落地 | 回收时 `scripts/collect_handoff.py <run-id> --path <handoff路径>` 从事件流抽最终文本写 Handoff 并回填 status.json；只对 `done` 放行，truncated/stuck 不收半成品 |

### Handoff 验收

`completed` 只表示执行结束。Orchestrator 回收 Handoff 后，按 `Done when` 逐项核对实际产物、回答和验证证据，全部满足才向使用者交付。缺项、未验证或与要求不符时，按 `SKILL.md` 的「跑完了但产出不对」处理；验收以 Handoff 与检查证据为准，受派方的完成声明只作线索。

## 默认实现：acpx

`acpx` 是 ACP（Agent Client Protocol）的无头命令行客户端，一条命令打通各家 coding agent，自带会话管理、权限策略与结构化事件流。

准备委派时若 `acpx` 不在 PATH：停下这件事，默认提议安装（以 https://acpx.sh 的当前方式为准，常见为 `npm i -g acpx`），并等使用者回答。未获确认不得安装；未获**明确拒绝**不得降级——沉默、追问、话题转移都不算拒绝。等待期间也不得改由编排者自己动手，那不叫降级，是跳过委派。拒绝后先提示「功能受限」再走降级，不要把降级说成完整替代。

```bash
run_dir=~/.cache/agent-roster/runs/"$run_id"   # 路由阶段已建好，decision.md 就在里面

acpx --cwd "<工作目录>" --format json --approve-reads <kind> exec "<prompt>" \
  > "$run_dir/run.ndjson" 2> "$run_dir/stderr.log"
```

`--cwd`、`--format`、`--approve-reads`、`--approve-all`、`--model` 等都是 **acpx 根级全局旗标**，必须写在 `<kind>` 之前；写在子命令之后会报 unknown option 或打印帮助退出。

调用方给出了 `model` 时，在 acpx 与 `<kind>` 之间加 `--model "<id>"`；未给出则不要加这个旗标。id 形态因适配器而异，广告列表与 CLI `--help` 都不可靠：

- 已知口径（2026-09-24 五适配器实测，形态各异，没有任何统一规则）：`cursor-agent acp` 用广告列表里的参数化完整 id（如 `grok-4.7[context=256k,reasoning_effort=high,fast=true]`）；`codex-acp` 用裸模型名（如 `MiniMax-M3`），传参数化形态会被拒；`claude-agent-acp` 用裸模型名且**不广告任何模型列表**（session/new 无 models 字段，无法按广告验证），只认 `ANTHROPIC_API_KEY` 环境变量（不读 `ANTHROPIC_AUTH_TOKEN`，也不读 CLI settings 里的等价变量），不传 `--model` 会落到适配器默认模型——自建网关无该渠道即报 503；`pi-acp` 拒裸名，必须用广告列表里带 provider 前缀的 id（如 `<provider>/MiniMax-M3`，以 session/new 响应为准，本地配置文件的裸 id 形态不适用）；`opencode` 用 provider 前缀 id（如 `<provider>/MiniMax-M3`），且其配置文件是运行时重写的活文件——自定义 provider 模型缺 `limit.output` 即启动失败，修复后下次运行可能被重写丢掉，委派前以当前文件状态复核；`qwen` 的 ACP 模型面完全由 `~/.qwen/settings.json` 的 `modelProviders` + `providerProtocol` + `security.auth.selectedType` 决定，注册后广告 id 形态为 `<model>(openai)`，`--model` 必须照抄，不注册时只有内置模型且请求发往其官方后端（OPENAI_BASE_URL 环境变量不被采用）。
- **冒烟门禁**：该 Endpoint+模型组合没有 L3 成功记录（画像「探测状态」或本仓库 trace）时，正式委派前必须先发一句 smoke prompt（如 `reply with just: ok`）验证认证、登录态与模型解析，确认响应正常后再发正式任务。L1/L2 探测通过**不构成**跳过冒烟的理由——认证口径、模型解析、会话建立只有 L3 能暴露。冒烟失败按「受派方没起来」处置。

- `--format json` 输出 NDJSON 事件流，`session/update` 事件里带工具调用、思考与 diff，不需要从终端色码里刮内容。
- 权限档位映射：只读用 `--approve-reads`（acpx 默认），可写用 `--approve-all`。
- `exec` 是一次性调用，不保存上下文；需要多轮时才用会话（`acpx <kind> sessions new` + `-s <名字>`）。

acpx 仍处于 alpha，命令表面会变。执行前若不确定，以 `acpx --help` 与 `acpx <kind> --help` 为准，不要照抄本文件里的参数。

## 已知的 Agent Kind 与适配器

**这张表是候选清单，不是事实。** `<kind>` 是 acpx 的**子命令名，不是可执行文件名**：acpx 为每个 kind 内置一条 argv，CLI 上游改名后这份内置 argv 会滞后于本机实际二进制——kind 在 acpx 里存在不蕴含它在本机跑得通。

不必另加环节去核对：本来必做的**冒烟**就是这层检查。冒烟失败且 `run.ndjson` 里是
`{"error":{"data":{"detailCode":"AGENT_SPAWN_ENOENT"}}}` 时，message 会直接印出 acpx 真正想跑的
argv（`Failed to spawn agent command: <argv>`）——拿那个名字去 `which`，十有八九是旧名。
**这是命名漂移，不是「没装」，也不是「该 Endpoint 不可用」**，按下面两级修法处置：

1. **主路径——在执行器 config 里登记实际 argv**（持久，之后 `acpx <kind> exec` 与 `delegate.py --kind` 照常可用）：`~/.acpx/config.json` 写 `{"agents": {"<kind>": {"argv": ["<真实二进制>", "--acp"]}}}`，项目级用 `.acpxrc.json`。覆盖对**内置 kind 同样生效**。
   - 改过 argv 后，已存在的 session 仍带着保存下来的旧 argv，必须 close 再重建；一次性 `exec` 不受影响。
2. **次路径——逃生阀**：`acpx --agent "<bin> <args>" <全局旗标> exec "<prompt>"`。该形态下**必须显式带 `exec`**——裸 prompt 会落到 session 路径，报 `NO_SESSION`（`acpxCode: NO_SESSION`）而非去拉适配器。全局旗标位置规则不变（仍须写在 `exec` 之前）。`delegate.py --agent` 走的就是这条，其余控制项（timeout、status.json、PID、decision.md）一样不少。

另一条环境错位：委派时**不要改 `HOME`**。多数 CLI 的登录态跟着 `HOME` 走，换了 HOME 会让 `session/new` 报 `Authentication required`，看着像「没登录」，实为读不到登录态。

| Kind | ACP 命令 |
| --- | --- |
| `claude` | `npx -y @agentclientprotocol/claude-agent-acp` |
| `codex` | `npx -y @agentclientprotocol/codex-acp` |
| `gemini` | `gemini --acp` |
| `cursor` | `cursor-agent acp` |
| `opencode` | `npx -y opencode-ai acp` |
| `qwen` | `qwen --acp` |
| `kiro` | `kiro-cli-chat acp` |
| `copilot` | `copilot --acp --stdio` |
| `pi` | `npx pi-acp` |
| `qoder` | acpx 内置 argv 为 `qodercli --acp`（**旧名**；该 CLI 现名 `qodercn`，曾用 `qoderclicn`）→ 本机多半要走上面的两级修法 |

## 受控执行（正式委派必须满足）

0. **用入口脚本，不手动拼命令**：`scripts/delegate.py` 把 run 目录创建、decision.md、status.json、timeout 兜底、acpx 启动合成一条命令（全局旗标位置、权限档位映射都在脚本内固定），杜绝手工拼接出错与漏带 timeout；`--env KEY=VAL` 可给委派进程注入认证环境变量。启动后的一切状态判定仍走第 3 条的 run_status.py。
1. **timeout 必填**：契约字段 `timeout` 不是文档摆设。长任务用外层 `timeout <seconds>` 或执行器等价旗标兜底；未设 timeout 的失败只能靠人肉发现。delegate.py 的 `--timeout` 必填即是落地。
1a. **只读委派设工具调用预算**：大仓只读评审或调研委派在 prompt 的 `Constraints` 中写明优先直读目标范围与只读工具调用软上限（默认 ≤20 次，仅对高风险疑点下钻相邻源码），防止受派方在 `timeout` 内无界探索导致输出前截断。
2. **PID 监控**：后台委派在启动时记录 PID（`echo $! > run-dir/pid`），之后只用 `ps -p "$(cat run-dir/pid)"` 判断存活。
3. **状态判定用脚本**：启动时把 endpoint/model/pid/started_at/timeout_seconds 写进 `run-dir/status.json`；之后用 `scripts/run_status.py <run-id>` 读状态（done / failed / stuck / truncated / cancelled / timed-out / running），不靠肉眼读 NDJSON 或 `pgrep`。
3a. **冒烟门禁用脚本裁决**：正式委派前用 `scripts/smoke_gate.py <host>/<kind> [model]` 查该组合有无 L3 成功记录——输出 `skip` 可直接委派，`required` 必须先发冒烟。不翻画像靠记忆裁决。
3b. **重试前检查用脚本**：重发前跑 `scripts/retry_check.py <run-id>`（PID 已退出 / 无残留适配器 / ndjson 停涨 / 失败已归类四项），全过才 `retry-allowed`。「同一 Endpoint 只重发一次」的额度核对仍是调用方的责任。
3c. **超时收尸用脚本**：后台 run 超时后进程可能还活着，用 `python3 scripts/delegate.py --kill <run-id>` 按记录的 PID 杀整进程组。
4. **禁用 `pgrep -f` 关键字匹配做存活判断**：轮询命令自身的命令行就含该关键字，`pgrep -f` 每次都命中自己，会无限误报「仍在运行」（实测造成小时级假等待）。同理适用于任何 `ps aux | grep <关键字>` 判断。
5. **完成判定看产物，不看中间输出**：有事件流时先确认最终文本长度与 stopReason，再宣布成功；半截输出（只有计划宣告、无最终产物）按失败处置（脚本判为 truncated）。

## 不用 acpx 时的降级

**进入条件**：本次委派的使用者已**明确拒绝**安装 `acpx`，且下面的受限清单已经说清。两条缺一就不要往下照抄命令——回到 `SKILL.md` 的门禁，先把委派停住。上一次委派走过降级，不是本次的进入条件。

降级不是对等路径。编排者直接对适配器命令说 ACP（stdio 上的 JSON-RPC 2.0）：`initialize` → `session/new` → `session/prompt`，自行处理权限请求与取消。`scripts/probe_endpoints.py` 的 L2 探测只做到 `initialize` 就断开，不是完整委派客户端。

**仍可走通**：一次性发出 prompt、取回文本、写成 Handoff。

**功能受限**（拒绝安装后必须向使用者说清这些再继续）：

- 会话持久化、排队、崩溃重连没有实现
- 只读 / 可写两档权限没有现成旗标，要自己接 `session/request_permission`
- 结构化事件流、超时终止要自己落到 Run 目录
- 失败时难以区分是受派方问题还是编排者没把协议走完

这正是第一版把 `acpx` 安装作为默认选项的原因。
