# Role 默认 Endpoint

一个文件：`<data_root>/agents/roles.yaml`。对照表里是具体 Endpoint，和名册一样放在私有数据里，不进本仓库。

只认下面这种行，不认任意 YAML。`#` 开头是注释。右侧空着表示这个 Role 还没配。

```text
<role-id>: <host>/<kind>
```

`<role-id>` 小写字母开头，其余为小写字母、数字或连字符。一行一个，行尾不写注释。

约定 id（名字可以另加）。调用方不点名，这些 id 就不参与这次选人：

- `developer`：完成已经确定的任务
- `planner`：把已经说清的需求写成方案
- `reviewer`：审方案
- `code-reviewer`：审代码
- `designer`：出界面方案并审界面

`scripts/resolve_role.py <role-id>` 的判定：

- 右侧有 Endpoint，`<data_root>/agents/<host>/<kind>.md` 存在，且该画像「探测状态」最新一条探测记录不含 `❌` 或 `⚠` → `verdict: use`（exit 0）
- 没配、没有这个 id、或文件不存在 → `verdict: ask`，`reason: unbound`（exit 1）
- Endpoint 写了，但名册里没有这份画像 → `verdict: ask`，`reason: missing`（exit 1）
- 画像在，但探测状态最新一条探测记录含 `❌` 或 `⚠` → `verdict: ask`，`reason: down`（exit 1）

exit 1 是「要问人」，不是脚本故障。exit 2 才是对照表或参数坏了。

`--write <role-id> <host>/<kind>` 改这个文件里的一行。只接受名册里已有画像的 Endpoint。何时允许调用，见 `selection.md` 的「角色」一节。

## 声明式角色槽位（可选扩展）

同一行可在 Endpoint 右侧附加可选默认模型与开工预加载 Skill（向后兼容旧单行格式）：

```text
<role-id>: <host>/<kind> | model=<model-id> | skills=<skill1,skill2>
```

- `model=` 与 `skills=` 均可选；示例：`developer: example-host/codex | model=gpt-5 | skills=taskflow`、`code-reviewer: example-host/claude | model=claude-sonnet | skills=way2cr`。
- `resolve_role.py <role-id>` 返回 `verdict: use` 时一并输出 `model:` 与 `skills:`，委派 prompt 将声明的 `skills` 写入受派方开工加载清单。
- 写入槽位使用 `resolve_role.py --write <role-id> <host>/<kind> [--model <id>] [--skills <s1,s2>]`（仍须先获使用者明确同意）。
