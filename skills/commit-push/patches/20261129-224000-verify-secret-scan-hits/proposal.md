# 命中密钥扫描后先逐条核验上下文再请用户确认

- target: skills/commit-push
- mode: update
- patch: 20261129-224000-verify-secret-scan-hits
- risk: low
- status: applied

## Intent

`SKILL.md`「push 前扫密钥」旧表述将完成标准停留在「停下，报告规则、文件和行号」，导致 agent 只转述扫描输出、跳过源码核验并把逐行查证的认知负荷转嫁给用户。现改为命中后先逐条读取对应文件与行号上下文完成核验，按「真密钥/存疑」与「明确误报」分流，并标明是否本次改动新增；仅在全部核验为明确误报且附带每条核验依据请用户确认后，才执行 `grepom push -f`。

## Files

- `skills/commit-push/SKILL.md`
- `skills/commit-push/tests/test_commit_push_contract.py`
