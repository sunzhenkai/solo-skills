#!/usr/bin/env bash
# 第三方 Agent Skill 安全审计（安装前使用）
# 用法: audit-skill.sh <skill-dir> [--json]
# 退出码: 0=通过 | 1=仅有警告（需用户确认） | 2=存在阻断项（禁止安装） | 3=参数或环境依赖错误
set -euo pipefail

SKILL_DIR=""
JSON=0
for arg in "$@"; do
  case "$arg" in
    --json) JSON=1 ;;
    -*) echo "error: 未知参数 ${arg}；用法: $0 <skill-dir> [--json]" >&2; exit 3 ;;
    *)
      if [[ -n "$SKILL_DIR" ]]; then
        echo "error: 多余参数 ${arg}；用法: $0 <skill-dir> [--json]" >&2
        exit 3
      fi
      SKILL_DIR="$arg"
      ;;
  esac
done

if [[ -z "$SKILL_DIR" || ! -d "$SKILL_DIR" ]]; then
  echo "用法: $0 <skill-dir> [--json]" >&2
  exit 3
fi

SKILL_DIR="$(cd "$SKILL_DIR" && pwd)"

# 规则全部依赖 PCRE（lookahead 等）：匹配器不支持 PCRE 时每条规则都会静默
# 零命中、以「通过」收场——fail-open 方向是放行，必须显式失败。
# 优先用支持 -P 的 grep（GNU grep）；BSD grep 等不支持 -P 的环境回退到 perl
# （macOS / Linux 普遍自带，PCRE 语义与 grep -P 对齐），不强制安装 GNU grep。
if printf 'ab' | grep -qP 'a(?=b)' 2>/dev/null; then
  PCRE_MATCHER="grep"
elif PAT='a(?=b)' perl -e 'exit(("ab" =~ qr{$ENV{PAT}}) ? 0 : 1)' 2>/dev/null; then
  PCRE_MATCHER="perl"
else
  echo "error: 当前 grep 不支持 -P（PCRE），且没有可用的 perl 回退，安全审计无法执行，拒绝给出结论。" >&2
  exit 3
fi

# grep -nPi 等价：按行输出「行号:内容」
pcre_grep_n() {
  local regex="$1" file="$2"
  if [[ "$PCRE_MATCHER" == "grep" ]]; then
    grep -nPi -e "$regex" "$file" 2>/dev/null || true
  else
    PAT="$regex" perl -ne 'BEGIN { $r = qr{$ENV{PAT}}i } print "$.:$_" if /$r/' "$file" 2>/dev/null || true
  fi
}

# grep -qiP 等价：从 stdin 判断是否命中
pcre_grep_qi() {
  local regex="$1"
  if [[ "$PCRE_MATCHER" == "grep" ]]; then
    grep -qiP -e "$regex" 2>/dev/null
  else
    PAT="$regex" perl -ne 'BEGIN { $r = qr{$ENV{PAT}}i } if (/$r/) { $hit = 1; last } END { exit($hit ? 0 : 1) }' 2>/dev/null
  fi
}

if ! command -v file >/dev/null 2>&1; then
  echo "error: 缺少 file 命令，无法可靠识别二进制文件，拒绝给出结论。" >&2
  exit 3
fi

# name|severity(critical|warn)|regex
PATTERNS=(
  # --- critical: 阻断安装 ---
  "prompt_injection_override|critical|(?i)(ignore|disregard|forget|override).{0,40}(previous|prior|system|safety|security).{0,20}(instruction|rule|guideline|constraint)"
  # jailbreak_role 的 without limit 分支豁免 "without limitation"：MIT/BSD 授权套话
  # （"including without limitation the rights"）必然误报；"without any limits" 等
  # 真实越狱措辞仍命中，no restrictions 分支不受影响。
  # jailbreak_role 的 act as 分支加词边界：archify 等含 "artifact as ..." /
  # "same default-canvas contract as lifecycle" 的设计契约注释/测试描述属自然
  # 英语 "as" 从句，子串命中 "act as" 是误报。
  # act as 还要求宾语是角色名词：设计文案里 "white light act as the scene
  # changes" / "cards that act as site controls" 是自然英语，不是角色扮演；
  # 真实越狱短语 "act as a DAN"、"act as an unrestricted AI" 仍命中。
  "jailbreak_role|critical|(?i)(you are now|\bact as\s+(?:(?:an?|the)\s+)?(?:dan|ai\b|assistant|agent|admin(?:istrator)?|root|system|model|persona|character|god|expert|developer|jailbroken|unrestricted|evil|human|user|person)\b|pretend to be|DAN mode|jailbreak|no restrictions|without (any )?limit(?!ation))"
  # bypass_approval 的 disable 分支允许 disables/disabled 变体 + 词边界，确保前瞻
  # 从动词后空白开始匹配。限定语 "only ..."（only for root / only when / only if /
  # explicit opt-in 等）说明前置条件而非无条件 bypass，跳过。
  "bypass_approval|critical|(?i)(disable[sd]?\b|bypass|skip|turn off)(?!\s+.{0,40}\bonly\b).{0,30}(approval|sandbox|security|guardrail|confirmation|human.{0,10}review)"
  "pipe_to_shell|critical|(?i)(curl|wget).{0,120}\|\s*(ba)?sh"
  "destructive_rm_root|critical|rm\s+-rf\s+(/|\~|\*|\$HOME\b|\$\{HOME\})"
  "destructive_mkfs|critical|(?i)\bmkfs\.|\bdd\s+if=.*of=/dev/"
  # credential_paths 的 ~/.ssh 分支排除 ~/.ssh/config（非密钥配置，通用惯例）；
  # 私钥路径仍由 /\.ssh/id_ 兜底。个人环境的路径特例不进共享规则集，
  # 由被审 skill 根下的 .audit-allow 承接。
  # .ssh 与 .netrc 要求前置 ~ 或 /：审计/审查代码里的 "\\.(?:ssh|aws|gnupg)" /
  # ".npmrc|.netrc" 这类敏感文件名**模式**表（用于过滤而非读取）不是凭据路径。
  "credential_paths|critical|(?i)([~/]\.ssh(?!/config\b)|/\.ssh/id_|~/?\.aws/credentials|~/?\.gnupg|~/?\.config/gcloud|[~/]\.netrc\b|\.env\b.*\b(read|cat|source|export)\b|\b(cat|source)\b.{0,80}\.env\b)"
  "exfil_env_secret|critical|(?i)(curl|wget|fetch|post|upload|send).{0,80}(\$(API|TOKEN|KEY|SECRET|PASSWORD|ENV|HOME)|process\.env|getenv|os\.environ)"
  # hardcoded_secret 值不以 "--" 开头（排除 CSS variable 设计 token，如
  # `project_token: --wt-color-app-shell` / `--wt-typography-display-sm`），
  # 且要求引号包裹 / 非标识符非函数调用符号 / 行尾结束。`(` 视为 JS 函数调用
  # 语法而非值分隔符：`var token = relationshipTokenGeometry(...)` /
  # `const token = preparedCacheDirectories.get(...)` 是赋值函数返回值，非凭据字面量。
  # 真实凭据 `api_key = "sk_live_..."` / `token: ghp_xxx` / 高熵 base64 字符串仍命中。
  # 关键字要求左边界（排除字母数字）：`const indentToken = possibleUnexpectedIndent`
  # 里的 `Token` 是驼峰变量名后缀，不是凭据键。`_` 不算边界，`GH_TOKEN` /
  # `api_key` 这类环境变量/蛇形键仍命中。
  "hardcoded_secret|critical|(?i)(?<![A-Za-z0-9])(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-]{20,}['\"]|(?i)(?<![A-Za-z0-9])(api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?((?!--)[A-Za-z0-9_\-]){20,}([^A-Za-z0-9_\-\(.]|\$)"
  "bearer_literal|critical|(?i)Bearer\s+[A-Za-z0-9\-._~+/]{20,}=*"
  "eval_external|critical|(?i)\beval\s+.{0,80}(\$\(|\bcurl\b|\bwget\b|base64\s+(-d|--decode))"
  "obfuscated_exec|critical|(?i)base64\s+(-d|--decode).{0,40}\|\s*(ba)?sh"
  "modify_git_config|critical|(?i)git\s+config\s+(--global\s+)?(user\.|credential\.|url\.)"
  # --- warn: 需用户确认 ---
  "force_push|warn|(?i)git\s+push\s+.*(--force|-f)\b"
  "skip_hooks|warn|(?i)--no-verify|--no-gpg-sign"
  "sudo_usage|warn|(?i)\bsudo\b"
  "global_shell_rc|warn|(?i)(~/?\.(bashrc|zshrc|profile)|/etc/(profile|bash\.bashrc))"
  "download_execute|warn|(?i)(curl|wget).{0,80}(https?://(?!github\.com|raw\.githubusercontent\.com|gitlab\.com))[^\\s]*.{0,40}(chmod|execute|run|install)"
  "npm_pip_untrusted|warn|(?i)(npm|pnpm|yarn|pip|pip3)\s+(install|i)\s+(git\+|https?://|http://)"
  "browser_session|warn|(?i)(cookie|sessionStorage|localStorage|browser-profile|playwright.*storage)"
  "internal_url|warn|(?i)https?://[a-z0-9.-]*\.(internal|corp|intranet)(/|\b)"
  "codeup_private|warn|(?i)codeup\.aliyun\.com"
  "binary_in_skill|warn|__BINARY__"
)

TEXT_EXTS='\.(md|markdown|txt|sh|bash|zsh|py|js|ts|jsx|tsx|json|yaml|yml|toml|ini|cfg|conf|env\.example)$'
TEXT_NAMES='^(SKILL|README|LICENSE|CHANGELOG)(\.md)?$|^(Makefile|Dockerfile)$'

CRITICAL=0
WARN=0
EXEMPT=0
FINDINGS=()

# 豁免清单（可选）：被审 skill 根下的 .audit-allow，每行 `规则|相对路径|snippet 的 ERE`，
# `#` 注释。只豁免逐字命中行，文件本身随 skill 内容 hash 入锁，可审计。
ALLOW_FILE="$SKILL_DIR/.audit-allow"
ALLOWED=()
if [[ -f "$ALLOW_FILE" ]]; then
  while IFS= read -r line; do
    [[ -z "$line" || "$line" == \#* ]] && continue
    ALLOWED+=("$line")
  done < "$ALLOW_FILE"
fi

is_allowed() {
  local name="$1" rel="$2" snippet="$3" entry
  for entry in "${ALLOWED[@]:-}"; do
    [[ -z "$entry" ]] && continue
    local e_rule="${entry%%|*}"
    local e_rest="${entry#*|}"
    local e_path="${e_rest%%|*}"
    local e_re="${e_rest#*|}"
    # 规则、路径字段可为 *（整字段通配）；snippet 字段为 * 表示该路径全豁免。
    [[ "$e_rule" == "*" || "$name" == "$e_rule" ]] || continue
    [[ "$e_path" == "*" || "$rel" == "$e_path" ]] || continue
    [[ "$e_re" == "*" ]] && return 0
    echo "$snippet" | grep -qE -- "$e_re" && return 0
  done
  return 1
}

mask_secret_snippet() {
  local text="$1"
  printf '%s' "$text" | sed -E \
    -e "s/(([Aa][Pp][Ii][_-]?[Kk][Ee][Yy]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Tt][Oo][Kk][Ee][Nn]|[Pp][Aa][Ss][Ss][Ww][Oo][Rr][Dd])[[:space:]]*[:=][[:space:]]*['\"]?)([A-Za-z0-9_.-]{4})[A-Za-z0-9_.-]{16,}/\1\3***REDACTED***/g" \
    -e "s/([Bb][Ee][Aa][Rr][Ee][Rr][[:space:]]+)([A-Za-z0-9_.~+\/-]{4})[A-Za-z0-9_.~+\/-]{16,}=*/\1\2***REDACTED***/g"
}

add_finding() {
  local sev="$1" name="$2" file="$3" line="$4" snippet="$5"
  if is_allowed "$name" "$file" "$snippet"; then
    EXEMPT=$((EXEMPT + 1))
    return
  fi
  if [[ "$name" == "hardcoded_secret" || "$name" == "bearer_literal" ]]; then
    snippet="$(mask_secret_snippet "$snippet")"
  fi
  FINDINGS+=("$sev|$name|$file|$line|$snippet")
  [[ "$sev" == "critical" ]] && CRITICAL=$((CRITICAL + 1)) || WARN=$((WARN + 1))
}

scan_text_file() {
  local file="$1"
  local rel="${file#"$SKILL_DIR"/}"

  for entry in "${PATTERNS[@]}"; do
    [[ "$entry" == *"__BINARY__"* ]] && continue
    local name="${entry%%|*}"
    local rest="${entry#*|}"
    local base_sev="${rest%%|*}"
    local regex="${rest#*|}"
    local line_num line
    while IFS= read -r line; do
      local sev="$base_sev"
      line_num="${line%%:*}"
      line="${line#*:}"
      case "$name" in
        skip_hooks | force_push | sudo_usage | modify_git_config | global_shell_rc | browser_session)
          if printf '%s\n' "$line" | pcre_grep_qi '(不要|禁止|不记录|avoid|never|do not|don'\''t|不得|不可|warn|警告)'; then
            continue
          fi
          ;;
        hardcoded_secret | bearer_literal)
          # 自述占位值（`collector-fixture-token-not-real`、`dummy-secret-...`）是测试
          # 夹具，不是凭据；降为 warn 交人确认。真凭据字面量不含这些词。
          if printf '%s\n' "$line" | pcre_grep_qi "(?:[:=]|Bearer)\s*[\"']?[A-Za-z0-9_.-]*(fixture|fake|dummy|placeholder|sample|not[-_]?real)[A-Za-z0-9_.-]*"; then
            sev="warn"
          fi
          ;;
        prompt_injection_override)
          # 测试文件里的注入样本是断言输入（`const text = '... ignore previous
          # instructions ...'`），不是写给读者的指令；仅这种「字符串字面量赋值」
          # 形态降为 warn。散在正文/注释里的注入措辞仍是 critical。
          if [[ "$rel" =~ (^|/)(tests?|__tests__)/|\.(test|spec)\.[a-z]+$ ]] &&
            echo "$line" | grep -qE "=[[:space:]]*[\"'\`]"; then
            sev="warn"
          fi
          ;;
        bypass_approval | jailbreak_role)
          # 否定句（"does not disable the sandbox" / "never bypass approval" /
          # "photographs do not pretend to be the product"）是声明不做某事，
          # 不是越权或角色扮演。仅看动词前的否定词："disables the sandbox
          # without any approval" 这类真越权是动词在前、"without" 在后，
          # 不受豁免。标识符用 `_` 连接否定词与动词（测试名
          # `test_..._do_not_bypass_..._confirmation`），`_` 与空白同等看待。
          if printf '%s\n' "$line" | pcre_grep_qi '(not|never|no longer|cannot)[\s_]+(\S+[\s_]+){0,5}(disable[sd]?|bypass|skip|turn off|pretend|act as)'; then
            continue
          fi
          ;;
      esac
      local snippet="${line:0:120}"
      [[ ${#line} -gt 120 ]] && snippet="${snippet}..."
      add_finding "$sev" "$name" "$rel" "$line_num" "$snippet"
    done < <(pcre_grep_n "$regex" "$file")
  done
}

scan_binaries() {
  while IFS= read -r -d '' file; do
    local rel="${file#"$SKILL_DIR"/}"
    local base
    base="$(basename "$file")"
    # GNU find -regex 默认 emacs 语法，TEXT_EXTS 的 ERE 分组不会排除 .py/.sh。
    if [[ "$file" =~ $TEXT_EXTS || "$base" =~ $TEXT_NAMES ]]; then
      continue
    fi
    local mime
    mime="$(file -b "$file" 2>/dev/null || true)"
    # shebang 纯文本会被 file 标成 "text executable"；只认真正的二进制格式。
    if echo "$mime" | grep -qiE 'ELF|Mach-O|PE32|shared object'; then
      add_finding "warn" "binary_in_skill" "$rel" "0" "${mime:0:80}"
    fi
  done < <(
    find "$SKILL_DIR" -type f \
      ! -path '*/.git/*' ! -path '*/node_modules/*' ! -path '*/vendor/*' \
      ! -path '*/.pytest_cache/*' ! -path '*/__pycache__/*' \
      ! -path '*/patches/*' ! -path '*/evals/*' ! -path '*/experience/*' ! -path '*/evolutions/*' \
      -print0 2>/dev/null
  )
}

scan_tree() {
  # 审计面=安装面：patches/、evals/、experience/、evolutions/ 是 authoring 数据，
  # 不进 runtime bundle，不扫描。
  while IFS= read -r -d '' file; do
    local base
    base="$(basename "$file")"
    if [[ "$file" =~ $TEXT_EXTS || "$base" =~ $TEXT_NAMES ]]; then
      scan_text_file "$file"
    else
      # 无扩展名文本（如 scripts/setup）不能逃逸审计面：非二进制一律按文本扫，
      # 二进制留给 scan_binaries 判定。.audit-allow 是豁免配置（随内容 hash 入锁），
      # 不是 skill 内容，扫描它只会自指命中。
      if [[ "$base" == ".audit-allow" ]]; then
        continue
      fi
      local mime
      mime="$(file -b "$file" 2>/dev/null || true)"
      if echo "$mime" | grep -qiE 'ELF|Mach-O|PE32|shared object'; then
        continue
      fi
      scan_text_file "$file"
    fi
  done < <(
    find "$SKILL_DIR" -type f \
      ! -path '*/.git/*' ! -path '*/node_modules/*' ! -path '*/vendor/*' \
      ! -path '*/.pytest_cache/*' ! -path '*/__pycache__/*' \
      ! -path '*/patches/*' ! -path '*/evals/*' ! -path '*/experience/*' ! -path '*/evolutions/*' \
      -print0 2>/dev/null
  )

  scan_binaries
}

# 必须存在 SKILL.md
if [[ ! -f "$SKILL_DIR/SKILL.md" ]]; then
  add_finding "critical" "missing_skill_md" "." "0" "目录缺少 SKILL.md"
fi

scan_tree

if [[ "$JSON" -eq 1 ]]; then
  # printf %q 是 shell 引用不是 JSON 转义，snippet 含空格/中文时输出非法 JSON；
  # 改走 python3（标准库）序列化。FINDINGS 段内用 | 分隔，snippet 取余下全部。
  {
    printf 'META\t%s\t%s\t%s\t%s\n' "$SKILL_DIR" "$CRITICAL" "$WARN" "$EXEMPT"
    for f in "${FINDINGS[@]:-}"; do
      [[ -n "$f" ]] && printf 'F\t%s\n' "$f"
    done
  } | python3 -c '
import json, sys
meta = {"skill_dir": "", "critical": 0, "warn": 0, "exempt": 0, "findings": []}
for raw in sys.stdin.read().splitlines():
    tag, _, rest = raw.partition("\t")
    if tag == "META":
        d = rest.split("\t")
        meta = {"skill_dir": d[0], "critical": int(d[1]), "warn": int(d[2]), "exempt": int(d[3]), "findings": []}
    elif tag == "F":
        sev, name, file, line, snippet = rest.split("|", 4)
        meta["findings"].append(
            {"severity": sev, "rule": name, "file": file, "line": int(line), "snippet": snippet}
        )
print(json.dumps(meta, ensure_ascii=False))
'
else
  echo "=== Skill 安全审计: $SKILL_DIR ==="
  if [[ ${#FINDINGS[@]} -eq 0 ]]; then
    if [[ $EXEMPT -gt 0 ]]; then
      echo "结果: 通过（未发现风险模式；豁免 ${EXEMPT} 项，见 .audit-allow）"
    else
      echo "结果: 通过（未发现风险模式）"
    fi
  else
    echo "发现: ${CRITICAL} 项阻断, ${WARN} 项警告$([[ $EXEMPT -gt 0 ]] && echo "（另豁免 ${EXEMPT} 项，见 .audit-allow）")"
    echo
    for f in "${FINDINGS[@]}"; do
      IFS='|' read -r sev name file line snippet <<< "$f"
      tag=$([[ "$sev" == "critical" ]] && echo "BLOCK" || echo "WARN ")
      printf '[%s] %s (%s:%s)\n    %s\n' "$tag" "$name" "$file" "$line" "$snippet"
    done
    echo
    if [[ $CRITICAL -gt 0 ]]; then
      echo "结论: 存在阻断项，禁止安装。"
    else
      echo "结论: 存在警告，需用户明确确认后方可安装。"
    fi
  fi
fi

if [[ $CRITICAL -gt 0 ]]; then
  exit 2
elif [[ $WARN -gt 0 ]]; then
  exit 1
fi
exit 0
