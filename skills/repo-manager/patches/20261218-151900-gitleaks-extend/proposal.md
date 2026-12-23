# 补充 grepom 自动加载 gitleaks.toml 与 [extend] 防呆

- target: skills/repo-manager
- mode: update
- patch: 20261218-151900-gitleaks-extend
- risk: low
- status: proposed

## Intent

在 `references/pitfalls.md` 的「grepom 配置与 GitLab 分组」一节补充一条通用踩坑：`grepom push` 与配置模式 `grepom scan` 会自动加载 `.grepom.yml` 同目录下的 `gitleaks.toml`，且该文件为完整 gitleaks 配置，必须保留 `[extend] useDefault = true`，否则只写 allowlist 时会静默替换默认规则导致空规则扫描；同时写明旧版 `--help` 核对方式、`extend.path` 解析规则与 allowlist 范围。只补充排障防呆文档，不改触发词、工作流或安全门禁。

## Conflict check

none。现有「安全推送」条目与 `references/git-ops.md` 均要求先完成 secret scan 再推送；本补充仅防止 allowlist 配置不当导致扫描规则静默失效，与既有规则一致。

## Rationale

`gitleaks.toml` 缺 `[extend] useDefault = true` 时不会报错，而是以空规则集放行推送，属于高隐蔽性配置坑；该经验从原 `grepom-cli` skill 迁入 `repo-manager` 后可跨实例复用且可由 `grepom push/scan --help` 直接核验。

## Files

- `skills/repo-manager/references/pitfalls.md`：在「安全推送」条目后新增 `gitleaks.toml` 与 `[extend]` 防呆条目。

## Validation

- 应用前：`git apply --check --recount skills/repo-manager/patches/20261218-151900-gitleaks-extend/change.patch`
- 应用后：`git diff --check -- skills/repo-manager/references/pitfalls.md`、`make check-names`、`make check-style`、`python3 -m pytest skills/repo-manager/tests tests -q`
