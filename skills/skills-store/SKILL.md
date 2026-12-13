---
id: skills-store
name: skills-store
description: "用 npx skills（vercel-labs/skills）搜索、安装、移除、更新 Agent Skills，外部 skill 安装前做安全审计。用户提及 skills store、技能商店、安装或搜索 skill、npx skills、skills.sh 时使用。"
---

# 技能商店

面向用户的输出默认使用简体中文。命令名、路径、代码、状态值与既成术语保持原文。

通过 [vercel-labs/skills](https://github.com/vercel-labs/skills) CLI 管理 Agent Skills，入口 `npx skills`（无需全局安装），发现目录 https://skills.sh/ 。命令、参数与用户说法→动作映射见 [references/cli.md](references/cli.md)，参数以 `npx skills --help` 为准。

## 作用域

安装、移除、更新都要落在明确的作用域上：用户说了就照用户的；没说时先问清项目还是全局（这是写入位置，猜错要返工）。

| 作用域 | 含义 | 标志 |
|--------|------|------|
| **项目**（当前目录） | 写入当前项目 `./<agent>/skills/`，可随仓库共享 | 不加 `-g`；update 用 `-p` |
| **全局** | 写入用户目录 `~/.../skills/`，跨项目可用 | `-g` / `--global` |

执行前用一句话复述作用域，例如「将安装到**当前项目**」。非交互环境加 `-y`。

## 硬性规则：外部 Skill 安全审计

**凡来源非已受信任第一方源仓的安装与更新，一律先审计、再安装。**

| 场景 | 是否审计 |
|------|----------|
| `npx skills add` 远程仓库 / URL | **必须** |
| `npx skills add` 本地路径（非受信任第一方源仓） | **必须** |
| `npx skills update` | **必须**（对新版本重新审计） |
| 受信任第一方源仓经本地同步分发 | 已由源仓维护，无需重复审计 |
| `find` / `list` / `use`（不安装） | 不审计 |

审计脚本在本 skill 的安装目录（`<this-skill>`，即本 SKILL.md 所在目录）下，执行前替换成实际路径：

```bash
AUDIT="<this-skill>/scripts/audit-skill.sh"
```

### 安装前工作流（先临时拉取 → 审计 → 再正式安装）

顺序：确认作用域 → 临时拉取 → `audit-skill.sh` 审计处置 → 正式安装 → 清理临时目录并 `list` 核对。

#### 步骤 2：临时拉取

```bash
# 分步执行时保留 AUDIT_DIR 供步骤 3–4 审计与复核，统一在步骤 6 清理（勿在单步子 shell 设 EXIT trap）
AUDIT_DIR="$(mktemp -d /tmp/skills-audit.XXXXXX)"
echo "$AUDIT_DIR"

# owner/repo → GitHub 浅克隆；GitLab / 任意 git URL 直接传 <git-url>；tree URL 用 -b <branch> 浅克隆后定位子目录
git clone --depth 1 "https://github.com/<owner>/<repo>.git" "$AUDIT_DIR/src"
# git clone --depth 1 "<git-url>" "$AUDIT_DIR/src"

# 若 source 已是本地目录
# cp -a /path/to/repo "$AUDIT_DIR/src"

# 列出仓库内 skill（辅助定位子目录）
npx skills add <source> --list
```

用 `find "$AUDIT_DIR/src" -name SKILL.md` 定位含 `SKILL.md` 的待审子目录（与 `--list` 一致）。

#### 步骤 3–4：审计与处置

```bash
bash "$AUDIT" "$AUDIT_DIR/src/<skill-path>"
# 可选 JSON：bash "$AUDIT" "$AUDIT_DIR/src/<skill-path>" --json
```

| 退出码 | 含义 | Agent 行为 |
|--------|------|--------------|
| `0` | 通过 | 继续安装 |
| `1` | 有警告 | **暂停**，向用户展示 findings，**必须**获得明确同意（如「仍要安装」） |
| `2` | 有阻断项 | **停止安装**；逐条复核（见下），说明原因，建议换来源或自行审查后改本地安装 |
| `3` | 参数或依赖错误 | **停止**；检查目录路径、未知参数或缺失依赖（支持 PCRE 的 `grep -P` 或 `perl` / `file`）后重试 |

向用户报告审计摘要时给规则名、文件、行号与截断片段；可能含密钥的完整匹配内容只留在本地。

**复核通道（阻断项）**：脚本靠关键词正则命中，判不出上下文，误报是常态。`exit 2` 时 **MUST** 打开每处命中读原文，逐条给出「真风险 / 误报」的判断与依据，再交用户决定。判为误报时，等用户针对该条明确豁免后再继续安装。规则集保持原样放行：**禁止**为了给某个 skill 放行而删规则或放宽关键词——那只会让下一个 skill 漏检；过宽 token、误把纯文本当二进制这类精度修复，另走本 Skill 的更新流程（skill-upgrader）。已知误报对照 [references/known-false-positives.md](references/known-false-positives.md)。

**审计范围与豁免**：审计面=安装面（跳过 `patches/`、`evals/`、`experience/`、`evolutions/` 等 authoring 数据）。被审 skill 可在根下放 `.audit-allow` 豁免自指文本（`规则|相对路径|snippet ERE`；只豁免逐字命中行，豁免项以计数展示，随内容 hash 入锁）。

**`-s '*'` / `--all` 批量安装**：应对**每个** skill 子目录分别审计；任一阻断则整批中止，除非用户明确只要通过项。

用户说「跳过安全检查 / 强制安装」时：仍执行审计并展示结果。警告级可由用户明确承担风险后放行；阻断级**不接受**这类笼统口令，必须先逐条复核、给出误报依据，再由用户针对具体条目明确豁免。

#### 步骤 5：正式安装

审计通过（或用户已逐条豁免）且作用域已确认后，按 [references/cli.md](references/cli.md) 执行 `npx skills add`，装完 `list` 核对。

- **`update` 预审**：先从项目/全局 lockfile 或 `npx skills list [-g] --json` 解析已安装 skill 的上游仓库与子路径，临时浅克隆新版本并逐个执行 `audit-skill.sh`；元数据缺失无法定位上游时停下向用户确认来源，审计通过后再执行 `npx skills update -p/-g -y`。
- **`remove` 确认**：先按作用域执行 `npx skills list [-g]` 核对实际存在项及受影响 agent，向用户确认具体 skill、作用域与 `-a` 范围后再执行 `npx skills remove ... -y`，删后 `list` 核对。

## 与第一方源仓同步的关系

`skills-store` 安装的第三方 skill 落在各 agent 的 project/global 目录，不自动进入第一方源仓；需纳入统一维护时先审计并保留来源许可再并入源仓同步（`~/.agents/skills/` 仅为只读同步镜像）。

## 执行清单（做完的标志）

```
- [ ] 已确认操作：find / add / list / remove / update / use
- [ ] add / update 外部来源：已临时拉取并完成 audit-skill.sh
- [ ] 阻断项已拒绝或逐条豁免；警告项已获用户明确确认
- [ ] add / remove / update 已明确：项目 或 全局
- [ ] 需要时已指定 -a <agent> 与 -s <skill>；非交互加 -y
- [ ] 临时目录已清理；执行后 list 核对并告知用户路径含义
```

经验沉淀与正文演进走 `skill-upgrader`。
