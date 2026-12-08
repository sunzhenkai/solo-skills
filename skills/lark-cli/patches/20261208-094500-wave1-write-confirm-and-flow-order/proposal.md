# Wave 1：补齐飞书外发确认门禁、重排执行顺序并补跨域串行默认

- target: skills/lark-cli
- mode: update
- patch: 20261208-094500-wave1-write-confirm-and-flow-order
- risk: high
- status: proposed

## Intent

1. 为飞书所有外部写操作（发送/创建/修改/删除/改权限）补齐执行前展示目标、摘要与身份并经用户确认的硬闸（跨对象/批处理隔离确认）。
2. 重排执行流程第 1–3 步消除 `command -v` 与 `lark-shared` 的依赖倒置。
3. 在门 3 补齐跨业务域复合任务串行加载默认路径，并替换不可执行的 no-op 遗忘句。
4. 缺 `lark-cli` 时改由用户确认后再全局安装，并去除私有 `dotf` 耦合。

## Conflict check

与现有 `test_lark_cli_contract.py` 全部断言兼容，并新增确认门禁守卫断言。

## Rationale

飞书消息/邮件/审批/文档修改为不可逆对外副作用，需前置确认；原执行流程先查 CLI 再检二进制、先登录再读 `lark-shared` 顺序倒置。

## Files

- `skills/lark-cli/SKILL.md`
- `skills/lark-cli/tests/test_lark_cli_contract.py`

## Validation

- `git apply --check --recount skills/lark-cli/patches/20261208-094500-wave1-write-confirm-and-flow-order/change.patch`
- `python3 -m unittest discover -s skills/lark-cli/tests -p 'test_*.py'`
