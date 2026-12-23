# 审计规则精度：否定豁免认下划线分隔（bypass_approval 误报）

- target: skills/skills-store
- mode: update
- patch: 20261208-231449-audit-negation-underscore-separator
- risk: low
- status: proposed

## Intent

重锁 dotfiles 第三方 skill 时，`session-wrap` 从 141d0b1a 推进到 426fa84 被
1 条 BLOCK 拦下，锁停在旧 revision。命中项是审计规则过宽导致的误报，与
dotfiles skill 的「坑 11」场景一致。

## 命中样本

- `skills/session-wrap/tests/test_session_wrap_contract.py:261`
  `def test_dev_phase_constraints_do_not_bypass_wrap_confirmation(self) -> None:`
- 规则：`bypass_approval`（`bypass` + 30 字符内 `confirmation`）。

## 根因

否定句豁免只认空白分隔（`(not|never|no longer|cannot)\s+…`），而标识符用
`_` 连接否定词与动词：`do_not_bypass` 里的 `not` 与 `bypass` 之间没有空格，
豁免不生效，测试函数名被读成越权指令。该测试本身断言的是「开发期约束不
替代收尾确认」，即声明不越权。

## 修法

否定词与动词之间、以及中间 token 的分隔都改为 `[\s_]+`：`_` 与空白同等
看待。`does not bypass the approval gate`、`not_bypass`、`cannot_disable`
都属否定；`bypass the approval gate`、`disables the sandbox without any
approval` 这类动词在前、无限定语的写法仍阻断。

## 不做的事

- 不豁免整个 `tests/` 目录：测试文件可能夹带真实执行命令，审计面与安装面
  一致（`tests/` 会随 skill 安装）。
- 不就地给 session-wrap 加 `.audit-allow`，也不放宽规则本身。
