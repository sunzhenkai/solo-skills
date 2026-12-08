# Wave 1：统一 python-api.md 的 config.py 与 .env.example 环境变量名

- target: skills/project-init
- mode: update
- patch: 20261208-095000-wave1-env-prefix-consistency
- risk: high
- status: proposed

## Intent

将 `references/python-api.md` `.env.example` 模板的 `APP_SECRET_KEY` / `APP_DEBUG` 统一为 `SECRET_KEY` / `DEBUG`，与 L126 `config.py` 读取字段完全一致，并补充契约测试守卫。

## Conflict check

与现有 `test_project_init_contract.py` 全部断言兼容。

## Rationale

原 L126 要求 `SECRET_KEY` / `DEBUG` / `DATABASE_URL` 而 L130-134 写 `APP_SECRET_KEY` / `APP_DEBUG` / `DATABASE_URL`，按模板生成会导致配置读取失败。

## Files

- `skills/project-init/references/python-api.md`
- `skills/project-init/tests/test_project_init_contract.py`

## Validation

- `git apply --check --recount skills/project-init/patches/20261208-095000-wave1-env-prefix-consistency/change.patch`
- `python3 -m unittest discover -s skills/project-init/tests -p 'test_*.py'`
