#!/usr/bin/env python3
"""Helpers for /way2cr: resolve repos, inspect/preview changes, probe engines & prefs, parse MR/PR, render & write docs."""

from __future__ import annotations

import argparse
import fnmatch
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import quote, urlparse
import urllib.request

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

SKIP_DIRS = {
    ".git",
    "node_modules",
    "vendor",
    "dist",
    "build",
    ".venv",
    "__pycache__",
    "target",
    ".tox",
}
PRIORITY_ORDER = ("P0", "P1", "P2", "P3", "P4")
ALLOWED_ENGINES = ("builtin", "claude", "codex", "ocr")
MODEL_ENGINES = ("claude", "codex", "ocr")
SENSITIVE_KEY_PARTS = ("key", "token", "secret", "password", "passwd", "auth", "credential")
DEFAULT_CLAUDE_MODELS = ("sonnet", "opus", "haiku")
DEFAULT_CODEX_MODELS = ("o3", "gpt-5.2", "gpt-5.1-codex")
GUIDELINE_CANDIDATES = (
    "AGENTS.md",
    "CLAUDE.md",
    ".cursorrules",
    "CONTRIBUTING.md",
    ".github/copilot-instructions.md",
)
LOCKFILE_NAMES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "Cargo.lock",
    "go.sum",
    "poetry.lock",
    "uv.lock",
    "Gemfile.lock",
    "composer.lock",
}
GENERATED_PATTERNS = ("*.min.js", "*.min.css", "*.map", "*.pb.go")
BINARY_EXTS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".svg",
    ".pdf",
    ".zip",
    ".gz",
    ".tar",
    ".tgz",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".mp3",
    ".mp4",
    ".mov",
    ".wasm",
    ".pyc",
    ".so",
    ".dylib",
    ".dll",
    ".exe",
}
GITLAB_MR = re.compile(
    r"^https?://(?P<host>[^/]+)/(?P<project>.+?)/-/?merge_requests/(?P<iid>\d+)(?:[/?#].*)?$",
    re.I,
)
GITLAB_MR_ALT = re.compile(
    r"^https?://(?P<host>[^/]+)/(?P<project>.+?)/merge_requests/(?P<iid>\d+)(?:[/?#].*)?$",
    re.I,
)
GITHUB_PR = re.compile(
    r"^https?://(?P<host>[^/]+)/(?P<owner>[^/]+)/(?P<repo>[^/]+)/pull/(?P<iid>\d+)(?:[/?#].*)?$",
    re.I,
)
P0_RE = re.compile(
    r"(sql\s*injection|xss|rce|auth(?:entication)? bypass|越权|数据丢失|secret|凭证泄露|"
    r"任意文件|路径穿越|panic\b|segfault|生产事故|P0)",
    re.I,
)
P1_RE = re.compile(
    r"(race|deadlock|nil deref|npe|空指针|正确性|逻辑错误|并发安全|数据竞争|丢事件|"
    r"broken api|崩溃|crash|P1)",
    re.I,
)
P2_RE = re.compile(
    r"(error handling|missing test|缺少测试|可维护|资源泄露|timeout|重试|P2)",
    re.I,
)
SEVERITY_TO_PRIORITY = {
    "critical": "P0",
    "high": "P1",
    "medium": "P2",
    "low": "P3",
}
EVIDENCE_LABELS = {
    "reproduced": "已复现",
    "traced": "已追踪",
    "unconfirmed": "待确认",
}
EVIDENCE_REQUIRED = ("P0", "P1")
# Errors printed by the go tool itself (not by tests) when modules, toolchain, network or disk are unavailable.
ENV_ERROR_RE = re.compile(
    r"^(?:go: |\S+\.go:\d+:\d+: |\s+).*(?:module lookup disabled by GOPROXY=off|dial tcp|i/o timeout|"
    r"TLS handshake timeout|unrecognized import path|could not read Username)"
    r"|^go: .*(?:toolchain not available|requires go >= |download go\d)"
    r"|(?i:no space left on device|disk quota exceeded)"
)
DISK_FULL_RE = re.compile(r"no space left on device|disk quota exceeded", re.IGNORECASE)
GIT_DIFF_ARGS = ("--no-ext-diff", "--no-textconv", "--no-color")


class ReviewError(Exception):
    pass


def repo_root_from_script() -> Path:
    return Path.cwd()


def git(args: list[str], cwd: Path, check: bool = True, no_pager: bool = False) -> str:
    cmd = ["git", *(["--no-pager"] if no_pager else []), *args]
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise ReviewError(f"git {' '.join(args)} failed: {err}")
    return (proc.stdout or "").strip()


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        val = item.strip()
        if val and val not in seen:
            seen.add(val)
            out.append(val)
    return out


def default_prefs_path(override: str = "") -> Path:
    if override.strip():
        return Path(override).expanduser().resolve()
    env_path = os.environ.get("WAY2CR_PREFS", "").strip() or os.environ.get("WAY_TO_CR_PREFS", "").strip()
    if env_path:
        return Path(env_path).expanduser().resolve()
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else (Path.home() / ".config")
    return (base / "way2cr" / "prefs.json").resolve()


def _empty_prefs() -> dict[str, Any]:
    return {
        "version": 1,
        "default_engine": "",
        "persist_default": None,
        "engines": {
            "claude": {"model": "", "mode": ""},
            "codex": {"model": ""},
            "ocr": {"provider": "", "model": ""},
        },
        "comment_denylist": [],
        "updated_at": "",
    }


def _assert_safe_value(field: str, value: str) -> str:
    low = field.lower()
    if any(part in low for part in SENSITIVE_KEY_PARTS):
        raise ReviewError(f"refusing to store sensitive field: {field}")
    return value.strip()


def load_prefs(prefs_path: Path) -> dict[str, Any]:
    data = _empty_prefs()
    if not prefs_path.is_file():
        return data
    try:
        raw = json.loads(prefs_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReviewError(f"failed to read prefs {prefs_path}: {exc}") from exc
    if not isinstance(raw, dict):
        return data
    if raw.get("default_engine") in (*ALLOWED_ENGINES, ""):
        data["default_engine"] = str(raw.get("default_engine") or "")
    if isinstance(raw.get("persist_default"), bool) or raw.get("persist_default") is None:
        data["persist_default"] = raw.get("persist_default")
    raw_engines = raw.get("engines")
    if isinstance(raw_engines, dict):
        for eng in MODEL_ENGINES:
            entry = raw_engines.get(eng)
            if not isinstance(entry, dict):
                continue
            for k in data["engines"][eng]:
                if k in entry and isinstance(entry[k], str):
                    data["engines"][eng][k] = entry[k].strip()
    if isinstance(raw.get("comment_denylist"), list):
        data["comment_denylist"] = _dedupe([t for t in raw["comment_denylist"] if isinstance(t, str)])
    data["updated_at"] = str(raw.get("updated_at") or "")
    return data


def save_prefs(prefs_path: Path, data: dict[str, Any]) -> dict[str, Any]:
    clean = _empty_prefs()
    eng_default = str(data.get("default_engine") or "")
    if eng_default and eng_default not in ALLOWED_ENGINES:
        raise ReviewError(f"unsupported engine: {eng_default}")
    clean["default_engine"] = eng_default
    persist = data.get("persist_default")
    clean["persist_default"] = persist if isinstance(persist, bool) else None
    raw_engines = data.get("engines") or {}
    for eng in MODEL_ENGINES:
        src = raw_engines.get(eng) or {}
        if not isinstance(src, dict):
            continue
        for k in clean["engines"][eng]:
            val = src.get(k)
            if isinstance(val, str):
                clean["engines"][eng][k] = _assert_safe_value(k, val)
    clean["comment_denylist"] = _dedupe(list(data.get("comment_denylist") or []))
    clean["updated_at"] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    prefs_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".prefs-", suffix=".tmp", dir=str(prefs_path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(clean, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp_name, prefs_path)
    except Exception:
        if Path(tmp_name).exists():
            Path(tmp_name).unlink()
        raise
    return clean


def set_prefs(
    prefs_path: Path,
    *,
    engine: str = "",
    model: str = "",
    provider: str = "",
    mode: str = "",
    default_engine: str = "",
    set_default_engine: bool = False,
    persist_default: str = "",
    deny: list[str] | None = None,
    undeny: list[str] | None = None,
) -> dict[str, Any]:
    data = load_prefs(prefs_path)
    removed = {t.strip() for t in undeny or []}
    data["comment_denylist"] = [t for t in _dedupe([*data["comment_denylist"], *(deny or [])]) if t not in removed]
    if default_engine:
        if default_engine not in ALLOWED_ENGINES:
            raise ReviewError(f"unsupported default engine: {default_engine}")
        data["default_engine"] = default_engine
    if engine:
        if engine not in ALLOWED_ENGINES:
            raise ReviewError(f"unsupported engine: {engine}")
        if set_default_engine:
            data["default_engine"] = engine
    if persist_default:
        low = persist_default.strip().lower()
        if low in ("true", "yes", "save=yes"):
            data["persist_default"] = True
        elif low in ("false", "no", "save=no"):
            data["persist_default"] = False
        else:
            raise ReviewError("persist-default must be true/false or yes/no")
    if engine in MODEL_ENGINES:
        slot = data["engines"][engine]
        if model:
            slot["model"] = _assert_safe_value("model", model)
        if provider and "provider" in slot:
            slot["provider"] = _assert_safe_value("provider", provider)
        if mode and "mode" in slot:
            slot["mode"] = _assert_safe_value("mode", mode)
    elif model or provider or mode:
        raise ReviewError(f"engine {engine or '<none>'} does not store model/provider/mode")
    return save_prefs(prefs_path, data)


def clear_prefs(prefs_path: Path, *, engine: str = "") -> dict[str, Any]:
    data = load_prefs(prefs_path)
    if engine:
        if engine not in ALLOWED_ENGINES:
            raise ReviewError(f"unsupported engine: {engine}")
        if engine in MODEL_ENGINES:
            for k in list(data["engines"][engine]):
                data["engines"][engine][k] = ""
        if data.get("default_engine") == engine:
            data["default_engine"] = ""
    else:
        data = _empty_prefs()
    return save_prefs(prefs_path, data)


def _run_probe_cmd(cmd: list[str], timeout: int = 3) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        return proc.returncode, (proc.stdout or "").strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def _read_claude_settings(settings_path: Path) -> tuple[str, bool]:
    if not settings_path.is_file():
        return "", False
    try:
        raw = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "", False
    if not isinstance(raw, dict):
        return "", False
    model = str(raw.get("model") or "").strip()
    plugins = raw.get("enabledPlugins")
    has_plugin = False
    if isinstance(plugins, list):
        has_plugin = any("code-review" in str(p) for p in plugins)
    elif isinstance(plugins, dict):
        has_plugin = any("code-review" in str(k) and bool(v) for k, v in plugins.items())
    return model, has_plugin


def _read_claude_gateway(settings_path: Path) -> tuple[str, str]:
    """仅读取自定义 ANTHROPIC_BASE_URL 与鉴权 token（内存中消费，绝不写入返回值或日志）。"""
    if not settings_path.is_file():
        return "", ""
    try:
        raw = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "", ""
    if not isinstance(raw, dict):
        return "", ""
    env = raw.get("env")
    if not isinstance(env, dict):
        return "", ""
    base_url = str(env.get("ANTHROPIC_BASE_URL") or "").strip().rstrip("/")
    token = str(env.get("ANTHROPIC_AUTH_TOKEN") or env.get("ANTHROPIC_API_KEY") or "").strip()
    return base_url, token


def _probe_claude_gateway_models(base_url: str, token: str, timeout: float = 3.0) -> tuple[list[str], bool]:
    """自定义网关下 3s 超时只读探测 /v1/models；失败静默降级不阻断。"""
    if not base_url:
        return [], False
    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return [], False
    host = (parsed.hostname or "").lower()
    if host == "api.anthropic.com":
        return [], False
    headers = {"anthropic-version": "2023-06-01"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        headers["x-api-key"] = token
    req = urllib.request.Request(f"{base_url}/v1/models", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) != 200:
                return [], False
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (OSError, URLError, ValueError, TimeoutError):
        return [], False
    items = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        return [], False
    ids: list[str] = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip():
            ids.append(item["id"].strip())
        elif isinstance(item, str) and item.strip():
            ids.append(item.strip())
    deduped = _dedupe(ids)
    return deduped, bool(deduped)


def _read_codex_config(config_path: Path) -> tuple[list[str], str]:
    if not config_path.is_file():
        return [], ""
    try:
        text = config_path.read_text(encoding="utf-8")
    except OSError:
        return [], ""
    models: list[str] = []
    provider = ""
    if tomllib is not None:
        try:
            parsed = tomllib.loads(text)
            if isinstance(parsed, dict):
                if isinstance(parsed.get("model"), str) and parsed["model"].strip():
                    models.append(parsed["model"].strip())
                if isinstance(parsed.get("model_provider"), str):
                    provider = parsed["model_provider"].strip()
                profiles = parsed.get("profiles")
                if isinstance(profiles, dict):
                    for prof in profiles.values():
                        if isinstance(prof, dict) and isinstance(prof.get("model"), str) and prof["model"].strip():
                            models.append(prof["model"].strip())
                return _dedupe(models), provider
        except Exception:
            pass
    for m in re.finditer(r'^\s*model\s*=\s*["\']([^"\']+)["\']', text, re.M):
        models.append(m.group(1).strip())
    pm = re.search(r'^\s*model_provider\s*=\s*["\']([^"\']+)["\']', text, re.M)
    if pm:
        provider = pm.group(1).strip()
    return _dedupe(models), provider


def _parse_codex_debug_models(output: str) -> list[str]:
    if not output:
        return []
    try:
        data = json.loads(output)
        items = data.get("models") if isinstance(data, dict) else data
        if isinstance(items, list):
            out = []
            for item in items:
                if isinstance(item, str):
                    out.append(item)
                elif isinstance(item, dict):
                    mid = item.get("id") or item.get("slug") or item.get("model") or item.get("name")
                    if isinstance(mid, str) and mid.strip():
                        out.append(mid.strip())
            return _dedupe(out)
    except json.JSONDecodeError:
        pass
    return []


OCR_PROVIDER_STOPWORDS = {
    "available",
    "built-in",
    "builtin",
    "configured",
    "custom",
    "default",
    "env",
    "example",
    "examples",
    "hint",
    "id",
    "list",
    "model",
    "name",
    "no",
    "none",
    "note",
    "provider",
    "providers",
    "run",
    "see",
    "status",
    "supported",
    "tip",
    "type",
    "usage",
    "use",
}


def _parse_ocr_providers(output: str) -> list[str]:
    clean_out = re.sub(r"\x1b\[[0-9;]*m", "", output)
    providers: list[str] = []
    for line in clean_out.splitlines():
        clean = line.strip()
        if not clean or clean.startswith(("#", "=", "─", "━", "┌", "└", "├", "│")) or clean.startswith("---"):
            continue
        if set(clean) <= set("-=_─━|+ "):
            continue
        if clean.endswith(":"):
            continue
        body = re.sub(r"^[•*-]\s+", "", clean)
        token = re.split(r"[\s:]+", body, maxsplit=1)[0].strip("*•-")
        if not token or not re.match(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$", token):
            continue
        if token.lower() in OCR_PROVIDER_STOPWORDS or token.isupper():
            continue
        if clean.endswith(".") and token[:1].isupper():
            continue
        providers.append(token)
    return _dedupe(providers)


def probe_engines(
    prefs_path: Path,
    *,
    engine: str = "",
    claude_settings: Path | None = None,
    codex_config: Path | None = None,
) -> dict[str, Any]:
    if engine and engine not in ALLOWED_ENGINES:
        raise ReviewError(f"unsupported engine: {engine}")
    prefs = load_prefs(prefs_path)
    detailed = bool(engine)
    targets = (engine,) if engine else ALLOWED_ENGINES
    results: dict[str, Any] = {}

    if "builtin" in targets:
        results["builtin"] = {
            "available": True,
            "needs_model_selection": False,
            "note": "使用当前会话模型，零额外依赖",
            "models": [],
        }

    if "claude" in targets:
        bin_path = shutil.which("claude")
        saved = prefs["engines"]["claude"]
        saved_model = saved.get("model", "")
        if detailed:
            cfg_path = claude_settings or (Path.home() / ".claude" / "settings.json")
            cfg_model, has_plugin = _read_claude_settings(cfg_path)
            base_url, token = _read_claude_gateway(cfg_path)
            live_models, gw_probed = _probe_claude_gateway_models(base_url, token)
            if gw_probed:
                candidates = _dedupe([*live_models, cfg_model, saved_model])
                source = "gateway+config"
            else:
                candidates = _dedupe([*DEFAULT_CLAUDE_MODELS, cfg_model, saved_model])
                source = "aliases+config"
            results["claude"] = {
                "available": bool(bin_path),
                "binary": bin_path or "",
                "needs_model_selection": True,
                "has_code_review_plugin": has_plugin,
                "configured_model": cfg_model,
                "models": candidates,
                "live_models": live_models,
                "gateway_probed": gw_probed,
                "models_source": source,
                "models_probed": True,
                "saved_model": saved_model,
                "saved_mode": saved.get("mode", ""),
                "has_saved_model": bool(saved_model),
            }
        else:
            results["claude"] = {
                "available": bool(bin_path),
                "binary": bin_path or "",
                "needs_model_selection": True,
                "models": [],
                "models_probed": False,
                "saved_model": saved_model,
                "saved_mode": saved.get("mode", ""),
                "has_saved_model": bool(saved_model),
            }

    if "codex" in targets:
        bin_path = shutil.which("codex")
        saved = prefs["engines"]["codex"]
        saved_model = saved.get("model", "")
        if detailed:
            cfg_path = codex_config or (Path.home() / ".codex" / "config.toml")
            cfg_models, cfg_provider = _read_codex_config(cfg_path)
            debug_models: list[str] = []
            if bin_path:
                code, out = _run_probe_cmd([bin_path, "debug", "models"], timeout=3)
                if code == 0:
                    debug_models = _parse_codex_debug_models(out)
            merged = _dedupe([*cfg_models, *debug_models, saved_model])
            source = "config+debug" if (cfg_models or debug_models) else "fallback"
            if not merged:
                merged = list(DEFAULT_CODEX_MODELS)
            results["codex"] = {
                "available": bool(bin_path),
                "binary": bin_path or "",
                "needs_model_selection": True,
                "configured_provider": cfg_provider,
                "models": merged,
                "models_source": source,
                "models_probed": True,
                "saved_model": saved_model,
                "has_saved_model": bool(saved_model),
            }
        else:
            results["codex"] = {
                "available": bool(bin_path),
                "binary": bin_path or "",
                "needs_model_selection": True,
                "models": [],
                "models_probed": False,
                "saved_model": saved_model,
                "has_saved_model": bool(saved_model),
            }

    if "ocr" in targets:
        bin_path = shutil.which("ocr")
        saved = prefs["engines"]["ocr"]
        saved_model = saved.get("model", "")
        saved_provider = saved.get("provider", "")
        version = ""
        providers: list[str] = []
        if detailed and bin_path:
            code_v, out_v = _run_probe_cmd([bin_path, "--version"], timeout=3)
            if code_v == 0:
                version = out_v
            code_p, out_p = _run_probe_cmd([bin_path, "llm", "providers"], timeout=5)
            if code_p == 0:
                providers = _parse_ocr_providers(out_p)
        results["ocr"] = {
            "available": bool(bin_path),
            "binary": bin_path or "",
            "version": version,
            "needs_model_selection": True,
            "providers": providers,
            "models": _dedupe([saved_model]) if (detailed and saved_model) else [],
            "models_probed": detailed,
            "saved_provider": saved_provider,
            "saved_model": saved_model,
            "has_saved_model": bool(saved_model),
        }

    return {
        "prefs_path": str(prefs_path),
        "default_engine": prefs.get("default_engine", ""),
        "persist_default": prefs.get("persist_default"),
        "engines": results,
    }


def iter_git_roots(codes: Path, max_depth: int = 8) -> list[Path]:
    if not codes.exists():
        return []
    start = codes.resolve()
    skip_expr: list[str] = []
    for name in sorted(SKIP_DIRS - {".git"}):
        skip_expr += ["-name", name, "-o"]
    find_cmd = [
        "find",
        str(start),
        "-maxdepth",
        str(max_depth),
        "(",
        *skip_expr[:-1],
        ")",
        "-prune",
        "-o",
        "-name",
        ".git",
        "-prune",
        "-print",
    ]
    proc = subprocess.run(find_cmd, capture_output=True, text=True, check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        return [Path(line).parent for line in proc.stdout.splitlines() if line.strip()]

    roots: list[Path] = []

    def walk(path: Path, depth: int) -> None:
        if (path / ".git").exists():
            roots.append(path)
        if depth >= max_depth:
            return
        try:
            entries = list(path.iterdir())
        except OSError:
            return
        for entry in entries:
            if not entry.is_dir() or entry.name in SKIP_DIRS:
                continue
            walk(entry, depth + 1)

    walk(start, 0)
    return roots


def find_git_root(path: Path) -> Path | None:
    cur = path if path.is_dir() else path.parent
    for candidate in [cur, *cur.parents]:
        if (candidate / ".git").exists():
            return candidate
    return None


def _parse_git_remote_url(url: str) -> tuple[str, str]:
    raw = url.strip()
    if not raw:
        return "", ""
    # git@host:group/repo.git
    scp_match = re.match(r"^(?:[^@/\s]+@)?(?P<host>[^:/\s]+):(?P<path>[^/].*)$", raw)
    if scp_match and "://" not in raw:
        host = scp_match.group("host").split(":", 1)[0].strip().lower()
        path = scp_match.group("path").strip().strip("/")
    else:
        url_match = re.match(r"^(?:https?|ssh)://(?:[^@/\s]+@)?(?P<host>[^/\s]+)/(?P<path>.+)$", raw, re.I)
        if not url_match:
            return "", ""
        host = url_match.group("host").split(":", 1)[0].strip().lower()
        path = url_match.group("path").strip().strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    return host, path.strip("/").lower()


def _origin_url(git_root: Path) -> str:
    return git(["remote", "get-url", "origin"], git_root, check=False)


def _origin_matches(git_root: Path, expected_project: str, expected_host: str = "") -> bool:
    exp_proj = expected_project.strip().strip("/")
    if exp_proj.endswith(".git"):
        exp_proj = exp_proj[:-4]
    exp_proj = exp_proj.lower()
    if not exp_proj:
        return True
    url = _origin_url(git_root)
    host, proj = _parse_git_remote_url(url)
    if not proj or proj != exp_proj:
        return False
    exp_host = expected_host.strip().split(":", 1)[0].lower()
    if exp_host and host != exp_host:
        return False
    return True


def _is_main_repo(git_root: Path) -> bool:
    return (git_root / ".git").is_dir()


def _is_under_dir(work_root: Path, git_root: Path, dirname: str) -> bool:
    for base in (work_root, work_root.resolve()):
        try:
            rel = git_root.relative_to(base)
            if rel.parts and rel.parts[0] == dirname:
                return True
        except ValueError:
            pass
        try:
            rel = git_root.resolve().relative_to(base.resolve())
            if rel.parts and rel.parts[0] == dirname:
                return True
        except ValueError:
            pass
    return False


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    out: list[Path] = []
    for p in paths:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            out.append(p)
    return out


def _resolve_expected_origin(
    mr_url: str = "",
    expected_project: str = "",
    expected_host: str = "",
) -> tuple[str, str]:
    proj = expected_project.strip()
    host = expected_host.strip()
    if mr_url.strip():
        parsed = parse_mr_url(mr_url)
        proj = proj or str(parsed.get("project") or "")
        host = host or str(parsed.get("host") or "")
    return proj, host


def _repo_payload(work_root: Path, raw: str, git_root: Path) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "input": raw,
        "git_root": _rel_display(work_root, git_root),
        "git_root_abs": str(git_root),
        "basename": git_root.name,
    }
    origin = _origin_url(git_root)
    if origin:
        payload["origin_url"] = origin
    return payload


def _select_candidate(
    work_root: Path,
    raw: str,
    matches: list[Path],
    *,
    expected_project: str = "",
    expected_host: str = "",
) -> dict[str, Any]:
    pool = _dedupe_paths(matches)
    if expected_project:
        matched = [p for p in pool if _origin_matches(p, expected_project, expected_host)]
        if not matched:
            cands = ", ".join(_rel_display(work_root, p) for p in pool)
            target = f"{expected_host}/{expected_project}" if expected_host else expected_project
            raise ReviewError(f"origin mismatch for {raw}: expected {target}, found candidates: [{cands}]")
        pool = matched

    if len(pool) == 1:
        return _repo_payload(work_root, raw, pool[0])

    codes_main = [p for p in pool if _is_under_dir(work_root, p, "codes") and _is_main_repo(p)]
    if len(codes_main) == 1:
        return _repo_payload(work_root, raw, codes_main[0])

    main_only = [p for p in pool if _is_main_repo(p)]
    if len(main_only) == 1:
        return _repo_payload(work_root, raw, main_only[0])

    return {
        "input": raw,
        "ambiguous": True,
        "candidates": [_rel_display(work_root, p) for p in pool],
    }


def resolve_repo(
    work_root: Path,
    raw: str,
    *,
    expected_project: str = "",
    expected_host: str = "",
    mr_url: str = "",
) -> dict[str, Any]:
    exp_proj, exp_host = _resolve_expected_origin(mr_url, expected_project, expected_host)
    name = raw.strip().rstrip("/")
    if not name:
        raise ReviewError("repo name is empty")

    workspace = work_root.resolve()
    if name in {"workspace", ".", str(workspace)}:
        if (workspace / ".git").exists():
            if exp_proj and not _origin_matches(workspace, exp_proj, exp_host):
                target = f"{exp_host}/{exp_proj}" if exp_host else exp_proj
                raise ReviewError(f"origin mismatch for {name}: expected {target}, got {_origin_url(workspace) or '<none>'}")
            payload = {
                "input": name,
                "git_root": ".",
                "git_root_abs": str(workspace),
                "basename": workspace.name,
            }
            origin = _origin_url(workspace)
            if origin:
                payload["origin_url"] = origin
            return payload
        raise ReviewError("workspace root is not a Git repository; specify a repository path")

    path = Path(name).expanduser()
    if path.is_absolute():
        target = path
        if not target.exists():
            raise ReviewError(f"path does not exist: {name}")
    else:
        candidate = workspace / path
        target = candidate if candidate.exists() else None

    if target is not None:
        git_root = find_git_root(target.resolve())
        if git_root is None:
            raise ReviewError(f"no git root for: {name}")
        if exp_proj and not _origin_matches(git_root, exp_proj, exp_host):
            exp_target = f"{exp_host}/{exp_proj}" if exp_host else exp_proj
            raise ReviewError(f"origin mismatch for {name}: expected {exp_target}, got {_origin_url(git_root) or '<none>'}")
        return _repo_payload(work_root, name, git_root)

    roots = _dedupe_paths(([workspace] if (workspace / ".git").exists() else []) + iter_git_roots(workspace))
    exact = [p for p in roots if p.name == name]
    if exact:
        return _select_candidate(
            work_root,
            name,
            exact,
            expected_project=exp_proj,
            expected_host=exp_host,
        )

    suffix = [p for p in roots if p.as_posix().endswith("/" + name)]
    if suffix:
        return _select_candidate(
            work_root,
            name,
            suffix,
            expected_project=exp_proj,
            expected_host=exp_host,
        )
    raise ReviewError(f"repo not found under workspace root: {name}")


def _rel_display(work_root: Path, git_root: Path) -> str:
    try:
        rel = git_root.resolve().relative_to(work_root.resolve()).as_posix()
        return rel if rel != "." else "."
    except ValueError:
        return str(git_root)


def default_branch(git_root: Path) -> str:
    head = git(["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], git_root, check=False)
    if head:
        return head.replace("refs/remotes/origin/", "").strip()
    for name in ("main", "master", "develop"):
        exists = git(["rev-parse", "--verify", "--quiet", name], git_root, check=False)
        remote = git(["rev-parse", "--verify", "--quiet", f"origin/{name}"], git_root, check=False)
        if exists or remote:
            return name
    current = git(["rev-parse", "--abbrev-ref", "HEAD"], git_root, check=False)
    return current or "main"


def comparison_ref(git_root: Path, branch: str) -> str:
    remote = git(["rev-parse", "--verify", "--quiet", f"origin/{branch}"], git_root, check=False)
    if remote:
        return f"origin/{branch}"
    return branch


def detect_guidelines(git_root: Path, ref: str = "") -> list[str]:
    """With `ref`, look at that revision: the local checkout may predate the guidelines the MR is held to."""
    if ref:
        tracked = set(git(["ls-tree", "--name-only", ref, "--", *GUIDELINE_CANDIDATES], git_root).splitlines())
        return [rel for rel in GUIDELINE_CANDIDATES if rel in tracked]
    return [rel for rel in GUIDELINE_CANDIDATES if (git_root / rel).is_file()]


def inspect_repo(
    work_root: Path,
    raw: str,
    *,
    expected_project: str = "",
    expected_host: str = "",
    mr_url: str = "",
) -> dict[str, Any]:
    resolved = resolve_repo(
        work_root,
        raw,
        expected_project=expected_project,
        expected_host=expected_host,
        mr_url=mr_url,
    )
    if resolved.get("ambiguous"):
        return resolved
    git_root = Path(resolved["git_root_abs"])
    branch = git(["rev-parse", "--abbrev-ref", "HEAD"], git_root, check=False) or "HEAD"
    porcelain = git(["status", "--porcelain"], git_root, check=False)
    dirty_paths = [line[3:] for line in porcelain.splitlines() if line.strip()]
    base = default_branch(git_root)
    cmp_ref = comparison_ref(git_root, base)
    ahead = 0
    if git(["rev-parse", "--verify", "--quiet", cmp_ref], git_root, check=False):
        count = git(["rev-list", "--count", f"{cmp_ref}..HEAD"], git_root, check=False)
        ahead = int(count or "0")
    dirty = bool(dirty_paths)
    on_default = branch == base or branch == f"origin/{base}"
    if dirty and ahead:
        recommendation = "ask"
        reason = "同时存在未提交改动和相对默认分支的提交，需用户确认审查范围"
    elif dirty:
        recommendation = "uncommitted"
        reason = "工作区有未提交改动（含 untracked）"
    elif ahead:
        recommendation = "default-branch"
        reason = f"当前分支相对 {cmp_ref} 超前 {ahead} 个提交"
    else:
        recommendation = "nothing"
        reason = "工作区干净且相对默认分支没有新提交"
    return {
        **resolved,
        "branch": branch,
        "default_branch": base,
        "comparison_ref": cmp_ref,
        "on_default": on_default,
        "dirty": dirty,
        "dirty_paths": dirty_paths,
        "ahead_of_default": ahead,
        "guidelines": detect_guidelines(git_root),
        "recommendation": recommendation,
        "reason": reason,
        "needs_confirm": True,
    }


def _exclude_reason(rel_path: str, is_binary: bool, extra_patterns: list[str]) -> str:
    name = Path(rel_path).name
    if is_binary or Path(rel_path).suffix.lower() in BINARY_EXTS:
        return "binary/media"
    if name in LOCKFILE_NAMES:
        return "lockfile"
    for pat in GENERATED_PATTERNS:
        if fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_path, pat):
            return "generated"
    for pat in extra_patterns:
        if fnmatch.fnmatch(rel_path, pat) or fnmatch.fnmatch(name, pat):
            return f"excluded({pat})"
    return ""


def _parse_numstat(output: str) -> dict[str, tuple[int, int, bool]]:
    stats: dict[str, tuple[int, int, bool]] = {}
    for line in output.splitlines():
        parts = line.split("\t", 2)
        if len(parts) < 3:
            continue
        add_s, del_s, path_s = parts
        if " => " in path_s:
            path_s = path_s.split(" => ")[-1].rstrip("}")
        is_bin = add_s == "-" or del_s == "-"
        ins = 0 if is_bin else int(add_s or "0")
        dels = 0 if is_bin else int(del_s or "0")
        stats[path_s] = (ins, dels, is_bin)
    return stats


def _parse_name_status(output: str) -> dict[str, str]:
    statuses: dict[str, str] = {}
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        code = parts[0].strip()
        path_s = parts[-1].strip()
        statuses[path_s] = code[0] if code else "M"
    return statuses


def _is_binary_file(path: Path) -> bool:
    try:
        chunk = path.read_bytes()[:4096]
    except OSError:
        return True
    return b"\x00" in chunk


def _count_lines(path: Path) -> int:
    try:
        return len(path.read_text(encoding="utf-8", errors="replace").splitlines())
    except OSError:
        return 0


def preview_changes(
    work_root: Path,
    raw_repo: str,
    *,
    mode: str,
    commit: str = "",
    from_ref: str = "",
    to_ref: str = "",
    exclude: str = "",
    expected_project: str = "",
    expected_host: str = "",
    mr_url: str = "",
) -> dict[str, Any]:
    resolved = resolve_repo(
        work_root,
        raw_repo,
        expected_project=expected_project,
        expected_host=expected_host,
        mr_url=mr_url,
    )
    if resolved.get("ambiguous"):
        return resolved
    git_root = Path(resolved["git_root_abs"])
    extra_patterns = [p.strip() for p in exclude.split(",") if p.strip()]
    entries: list[dict[str, Any]] = []
    meta_refs: dict[str, str] = {"from": "", "to": "", "commit": "", "merge_base": ""}

    if mode == "uncommitted":
        has_head = bool(git(["rev-parse", "--verify", "--quiet", "HEAD"], git_root, check=False))
        diff_target = ["HEAD"] if has_head else ["--cached"]
        ns_out = git(["diff", *GIT_DIFF_ARGS, "--numstat", *diff_target], git_root, check=False, no_pager=True)
        st_out = git(["diff", *GIT_DIFF_ARGS, "--name-status", *diff_target], git_root, check=False, no_pager=True)
        if not has_head and not ns_out:
            ns_out = git(["diff", *GIT_DIFF_ARGS, "--numstat"], git_root, check=False, no_pager=True)
            st_out = git(["diff", *GIT_DIFF_ARGS, "--name-status"], git_root, check=False, no_pager=True)
        numstats = _parse_numstat(ns_out)
        statuses = _parse_name_status(st_out)
        for p in sorted(set(numstats) | set(statuses)):
            ins, dels, is_bin = numstats.get(p, (0, 0, False))
            entries.append({"path": p, "status": statuses.get(p, "M"), "insertions": ins, "deletions": dels, "binary": is_bin})
        untracked = git(["ls-files", "--others", "--exclude-standard"], git_root, check=False, no_pager=True)
        for rel in untracked.splitlines():
            rel = rel.strip()
            if not rel:
                continue
            fp = git_root / rel
            is_bin = _is_binary_file(fp)
            lines = 0 if is_bin else _count_lines(fp)
            entries.append({"path": rel, "status": "untracked", "insertions": lines, "deletions": 0, "binary": is_bin})
    elif mode == "commit":
        if not commit.strip():
            raise ReviewError("mode=commit requires --commit <hash>")
        c_ref = commit.strip()
        meta_refs["commit"] = git(["rev-parse", "--short", c_ref], git_root, check=True)
        ns_out = git(["show", *GIT_DIFF_ARGS, "--numstat", "--format=", c_ref], git_root, check=True, no_pager=True)
        st_out = git(["show", *GIT_DIFF_ARGS, "--name-status", "--format=", c_ref], git_root, check=True, no_pager=True)
        numstats = _parse_numstat(ns_out)
        statuses = _parse_name_status(st_out)
        for p in sorted(set(numstats) | set(statuses)):
            ins, dels, is_bin = numstats.get(p, (0, 0, False))
            entries.append({"path": p, "status": statuses.get(p, "M"), "insertions": ins, "deletions": dels, "binary": is_bin})
    elif mode in ("default-branch", "range"):
        base = default_branch(git_root)
        f_ref = from_ref.strip() or comparison_ref(git_root, base)
        t_ref = to_ref.strip() or "HEAD"
        mb = git(["merge-base", f_ref, t_ref], git_root, check=False) or f_ref
        meta_refs["from"] = f_ref
        meta_refs["to"] = t_ref
        meta_refs["merge_base"] = mb
        diff_range = f"{mb}..{t_ref}"
        ns_out = git(["diff", *GIT_DIFF_ARGS, "--numstat", diff_range], git_root, check=True, no_pager=True)
        st_out = git(["diff", *GIT_DIFF_ARGS, "--name-status", diff_range], git_root, check=True, no_pager=True)
        numstats = _parse_numstat(ns_out)
        statuses = _parse_name_status(st_out)
        for p in sorted(set(numstats) | set(statuses)):
            ins, dels, is_bin = numstats.get(p, (0, 0, False))
            entries.append({"path": p, "status": statuses.get(p, "M"), "insertions": ins, "deletions": dels, "binary": is_bin})
    else:
        raise ReviewError(f"unsupported preview mode: {mode}")

    reviewable: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for item in entries:
        reason = _exclude_reason(item["path"], item["binary"], extra_patterns)
        clean = {
            "path": item["path"],
            "status": item["status"],
            "insertions": item["insertions"],
            "deletions": item["deletions"],
        }
        if reason:
            excluded.append({**clean, "reason": reason})
        else:
            reviewable.append(clean)

    return {
        **resolved,
        "mode": mode,
        **meta_refs,
        "guidelines": detect_guidelines(git_root, to_ref.strip() if mode == "range" else ""),
        "reviewable_files": reviewable,
        "excluded_files": excluded,
        "summary": {
            "reviewable": len(reviewable),
            "excluded": len(excluded),
            "insertions": sum(f["insertions"] for f in reviewable),
            "deletions": sum(f["deletions"] for f in reviewable),
        },
    }


def parse_mr_url(url: str) -> dict[str, Any]:
    text = url.strip()
    m = GITLAB_MR.match(text) or GITLAB_MR_ALT.match(text)
    if m:
        project = m.group("project").strip("/")
        basename = project.rsplit("/", 1)[-1]
        return {
            "kind": "gitlab",
            "host": m.group("host"),
            "project": project,
            "iid": int(m.group("iid")),
            "repo_hint": basename,
            "url": text,
        }
    m = GITHUB_PR.match(text)
    if m:
        return {
            "kind": "github",
            "host": m.group("host"),
            "project": f"{m.group('owner')}/{m.group('repo')}",
            "iid": int(m.group("iid")),
            "repo_hint": m.group("repo"),
            "url": text,
        }
    raise ReviewError(f"unsupported merge request URL: {url}")


def slugify(text: str, max_len: int = 48) -> str:
    out = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return (out or "change")[:max_len].rstrip("-")


def change_name(*, repo_basename: str, mode: str, branch: str = "", mr_iid: int | None = None, title: str = "", commit: str = "") -> str:
    base = slugify(repo_basename, 32)
    if mode == "mr" and mr_iid is not None:
        extra = slugify(title, 24) if title else ""
        return f"{base}-mr-{mr_iid}" + (f"-{extra}" if extra else "")
    if mode == "commit" and commit:
        return f"{base}-commit-{slugify(commit, 12)}"
    if mode == "uncommitted":
        return f"{base}-{slugify(branch or 'wip', 24)}-uncommitted"
    if mode == "default-branch":
        return f"{base}-{slugify(branch or 'branch', 24)}"
    return f"{base}-{slugify(mode or 'review', 24)}"


def classify_priority(content: str) -> str:
    if P0_RE.search(content or ""):
        return "P0"
    if P1_RE.search(content or ""):
        return "P1"
    if P2_RE.search(content or ""):
        return "P2"
    return "P3"


def _line_ref(comment: dict[str, Any]) -> str:
    start = int(comment.get("start_line") or 0)
    end = int(comment.get("end_line") or 0)
    path = comment.get("path") or "unknown"
    if start <= 0 and end <= 0:
        return path
    if end > start:
        return f"{path}:{start}-{end}"
    return f"{path}:{start or end}"


def _title(comment: dict[str, Any]) -> str:
    explicit = str(comment.get("title") or "").strip().splitlines()
    if explicit:
        first = explicit[0].strip()
        return first[:120] + ("…" if len(first) > 120 else "")
    content = (comment.get("content") or "").strip().splitlines()
    if not content:
        return "Untitled finding"
    first = content[0].strip()
    return first[:120] + ("…" if len(first) > 120 else "")


def _finding_body(comment: dict[str, Any], heading: str) -> str:
    raw = str(comment.get("content") or "").strip()
    if not raw:
        return ""
    lines = raw.splitlines()
    if lines and lines[0].strip() == heading:
        rest = "\n".join(lines[1:]).lstrip("\n")
        if rest:
            return rest
    return raw


def _evidence(comment: dict[str, Any]) -> tuple[str, str]:
    raw = comment.get("evidence")
    if not isinstance(raw, dict):
        return "", ""
    level = str(raw.get("level") or "").strip().lower()
    if level not in EVIDENCE_LABELS:
        return "", ""
    return level, str(raw.get("detail") or "").strip()


def _evidence_line(comment: dict[str, Any]) -> str:
    level, detail = _evidence(comment)
    if not level:
        return ""
    return f"依据：{EVIDENCE_LABELS[level]}" + (f" — {detail}" if detail else "")


def _evidence_flag(comment: dict[str, Any]) -> str:
    level, _ = _evidence(comment)
    if level == "unconfirmed":
        return "（待确认）"
    if not level and comment["priority"] in EVIDENCE_REQUIRED:
        return "（未标依据）"
    return ""


def missing_evidence(comments: list[dict[str, Any]]) -> list[str]:
    """P0/P1 findings without a verification level; `detail` is required so the label is checkable."""
    return [
        f"[{c['priority']}] {_title(c)} — {_line_ref(c)}"
        for c in comments
        if c["priority"] in EVIDENCE_REQUIRED and not all(_evidence(c))
    ]


def normalize_comments(result: dict[str, Any]) -> list[dict[str, Any]]:
    comments = list(result.get("comments") or [])
    out = []
    for item in comments:
        comment = dict(item)
        pri = str(comment.get("priority") or "").upper()
        if pri not in PRIORITY_ORDER:
            sev = str(comment.get("severity") or "").strip().lower()
            if sev in SEVERITY_TO_PRIORITY:
                comment["priority"] = SEVERITY_TO_PRIORITY[sev]
            else:
                comment["priority"] = classify_priority(str(comment.get("content") or ""))
        else:
            comment["priority"] = pri
        out.append(comment)
    out.sort(key=lambda c: (PRIORITY_ORDER.index(c["priority"]), c.get("path") or "", int(c.get("start_line") or 0)))
    return out


def counts(comments: list[dict[str, Any]]) -> dict[str, int]:
    data = {k: 0 for k in PRIORITY_ORDER}
    for comment in comments:
        data[comment["priority"]] += 1
    return data


def _extract_engine_llm(meta: dict[str, Any], result: dict[str, Any]) -> tuple[str, str, str]:
    engine = str(result.get("engine") or meta.get("engine") or "").strip()
    llm = result.get("llm") or {}
    provider = str(llm.get("provider") or meta.get("provider") or "").strip()
    model = str(llm.get("model") or meta.get("model") or "").strip()
    return engine, provider, model


def render_full(
    meta: dict[str, Any],
    result: dict[str, Any],
    comments: list[dict[str, Any]],
) -> str:
    tally = counts(comments)
    tally_line = " / ".join(f"{k}={tally[k]}" for k in PRIORITY_ORDER if tally[k] or k in ("P0", "P1", "P2", "P3"))
    engine, provider, model = _extract_engine_llm(meta, result)
    lines: list[str] = [
        "---",
        f"repo: {meta.get('repo', '')}",
        f"mode: {meta.get('mode', '')}",
        f"date: {meta.get('date', '')}",
        f"change_name: {meta.get('change_name', '')}",
        f"branch: {meta.get('branch', '')}",
        f"commit: {meta.get('commit', '')}",
        f"from: {meta.get('from', '')}",
        f"to: {meta.get('to', '')}",
        f"mr: {meta.get('mr_url', '')}",
        f"engine: {engine}",
        f"provider: {provider}",
        f"model: {model}",
        f"session_id: {result.get('session_id', '')}",
        f"status: {result.get('status', '')}",
        "---",
        "",
        f"# Code Review · {meta.get('change_name', '')}",
        "",
        "## Meta",
        "",
        f"- 仓库：`{meta.get('repo', '')}`",
        f"- 范围：{_format_scope(meta)}",
        f"- 分支：`{meta.get('branch', '')}`（默认 `{meta.get('default_branch', '')}`）",
    ]
    if meta.get("commit"):
        lines.append(f"- Commit：`{meta['commit']}`")
    if meta.get("reviewed_sha"):
        lines.append(f"- 审查版本：`{meta['reviewed_sha']}`")
    if meta.get("mr_url"):
        lines.append(f"- Merge Request：{meta['mr_url']}")
    if engine:
        lines.append(f"- 引擎：`{engine}`")
    summary = result.get("summary") or {}
    if summary:
        scan_parts = [
            f"files={summary.get('files_reviewed', '?')}",
            f"comments={summary.get('comments', len(comments))}",
        ]
        if summary.get("elapsed"):
            scan_parts.append(f"elapsed={summary['elapsed']}")
        if result.get("session_id"):
            scan_parts.append(f"session=`{result.get('session_id', '')}`")
        lines.append(f"- 扫描：{' '.join(scan_parts)}")
    if provider and model:
        lines.append(f"- LLM：`{provider}` / `{model}`")
    elif provider or model:
        lines.append(f"- LLM：`{provider or model}`")
    guidelines = meta.get("guidelines") or []
    if guidelines:
        lines.append(f"- 项目底线：{', '.join(f'`{g}`' for g in guidelines)}")
    if result.get("message"):
        lines.append(f"- Message：{result['message']}")
    lines += ["", "## 统计", "", tally_line, "", "## Findings（完整）", ""]
    if not comments:
        lines.append("No findings.")
    else:
        for pri in PRIORITY_ORDER:
            group = [c for c in comments if c["priority"] == pri]
            if not group:
                continue
            lines += [f"### {pri}", ""]
            for i, comment in enumerate(group, 1):
                heading = _title(comment)
                body = _finding_body(comment, heading)
                lines += [
                    f"#### {i}. {heading}",
                    "",
                    f"- 位置：`{_line_ref(comment)}`",
                    f"- 优先级：{pri}",
                    "",
                ]
                if body:
                    lines += [body, ""]
                if _evidence_line(comment):
                    lines += [_evidence_line(comment), ""]
                if comment.get("existing_code"):
                    lines += ["**现有代码**", "", "```", str(comment["existing_code"]).rstrip(), "```", ""]
                if comment.get("suggestion_code"):
                    lines += ["**建议改法**", "", "```", str(comment["suggestion_code"]).rstrip(), "```", ""]
                if comment.get("thinking"):
                    lines += ["**推理**", "", str(comment["thinking"]).rstrip(), ""]
    warnings = result.get("warnings") or []
    if warnings:
        lines += ["## Warnings", ""]
        for item in warnings:
            lines.append(f"- {item}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _code_block(code: str) -> list[str]:
    fence = "````" if "```" in code else "```"
    return [fence, code.rstrip(), fence, ""]


def _comment_finding(comment: dict[str, Any], heading_prefix: str) -> list[str]:
    heading = _title(comment)
    lines = [f"**{heading_prefix} {heading}**（`{_line_ref(comment)}`）", ""]
    body = _finding_body(comment, heading)
    if body and body != heading:
        lines += [body, ""]
    if _evidence_line(comment):
        lines += [_evidence_line(comment), ""]
    suggestion = str(comment.get("suggestion_code") or "").strip("\n")
    if suggestion:
        block = _code_block(suggestion)
        if len(suggestion.splitlines()) <= 3:
            lines += ["建议：", "", *block]
        else:
            lines += ["<details><summary>建议改法</summary>", "", *block, "</details>", ""]
    return lines


def render_comment(meta: dict[str, Any], result: dict[str, Any], comments: list[dict[str, Any]]) -> str:
    """Body for MR/commit comments: findings only; run metadata and quoted source stay in the archived report."""
    tally = counts(comments)
    head = [f"审查版本 `{str(meta['reviewed_sha'])[:12]}`"] if meta.get("reviewed_sha") else []
    head.append(" / ".join(f"{k}={tally[k]}" for k in PRIORITY_ORDER if tally[k] or k != "P4"))
    lines = [f"# Code Review · {meta.get('change_name', '')}", "", " · ".join(head), ""]
    warnings = [str(w).strip() for w in result.get("warnings") or []]
    if comments:
        for i, comment in enumerate(comments, 1):
            lines += _comment_finding(comment, f"{i}. [{comment['priority']}]")
        notes = [w for w in warnings if "[verified]" not in w]
    else:
        lines += ["No findings.", ""]
        notes = warnings
    if notes:
        lines += ["说明：", "", *(f"- {w}" for w in notes)]
    return "\n".join(lines).rstrip() + "\n"


def assert_comment_allowed(text: str, denylist: list[str]) -> None:
    hits = [
        f"line {no}: {term}"
        for no, line in enumerate(text.splitlines(), 1)
        for term in denylist
        if term.lower() in line.lower()
    ]
    if hits:
        raise ReviewError(f"comment contains denylisted terms ({'; '.join(hits[:20])}); fix the result JSON and retry")


def _format_scope(meta: dict[str, Any]) -> str:
    mode = str(meta.get("mode", "") or "")
    frm = str(meta.get("from", "") or "")
    to = str(meta.get("to", "") or "")
    commit = str(meta.get("commit", "") or "")
    if frm or to:
        return f"`{mode}` `{frm}` → `{to}`"
    if commit:
        return f"`{mode}` `{commit[:12]}`"
    return f"`{mode}`"


def render_summary(
    meta: dict[str, Any],
    comments: list[dict[str, Any]],
    doc_path: str = "",
    result: dict[str, Any] | None = None,
) -> str:
    tally = counts(comments)
    tally_line = " ".join(f"{k}={tally[k]}" for k in PRIORITY_ORDER if tally[k] or k in ("P0", "P1", "P2", "P3"))
    engine, provider, model = _extract_engine_llm(meta, result or {})
    lines = [
        f"## Review 总结 · {meta.get('change_name', '')}",
        "",
        f"范围：`{meta.get('repo', '')}` / {_format_scope(meta)}",
    ]
    if engine or model or provider:
        parts = [p for p in (engine, provider if provider != engine else "", model) if p]
        lines.append(f"方案：`{' / '.join(parts)}`")
    lines.append(f"结论：{tally_line}")
    if doc_path:
        lines.append(f"完整文档：`{doc_path}`")
    lines.append("")
    if not comments:
        lines.append("No findings.")
        verified = [
            str(w).strip()
            for w in ((result or {}).get("warnings") or [])
            if "[verified]" in str(w)
        ]
        if verified:
            lines += ["", "### 核验摘要", ""] + [f"- {w}" for w in verified]
        return "\n".join(lines).rstrip() + "\n"
    for pri in PRIORITY_ORDER:
        group = [c for c in comments if c["priority"] == pri]
        if not group:
            continue
        lines.append(f"### {pri}")
        lines.append("")
        for comment in group:
            lines.append(f"- [{pri}] {_title(comment)} — `{_line_ref(comment)}`{_evidence_flag(comment)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def update_index(reviews_root: Path, meta: dict[str, Any], tally: dict[str, int], doc_rel: str) -> None:
    index = reviews_root / "INDEX.md"
    header = (
        "# Code reviews\n\n"
        "| 日期 | change | 仓库 | 范围 | 引擎 | P0 | P1 | P2 | P3 | 文档 |\n"
        "|------|--------|------|------|------|----|----|----|----|------|\n"
    )
    engine = str(meta.get("engine") or "-")
    row = (
        f"| {meta.get('date', '')} | {meta.get('change_name', '')} | `{meta.get('repo', '')}` | "
        f"{meta.get('mode', '')} | {engine} | {tally.get('P0', 0)} | {tally.get('P1', 0)} | {tally.get('P2', 0)} | "
        f"{tally.get('P3', 0)} | [{meta.get('change_name', '')}]({doc_rel}) |"
    )
    if not index.exists():
        index.write_text(header + row + "\n", encoding="utf-8")
        return
    text = index.read_text(encoding="utf-8")
    lines = text.splitlines()
    key = f"| {meta.get('date', '')} | {meta.get('change_name', '')} |"
    kept = [ln for ln in lines if not ln.startswith(key)]
    if len(kept) < 3:
        index.write_text(header + row + "\n", encoding="utf-8")
        return
    kept.append(row)
    index.write_text("\n".join(kept).rstrip() + "\n", encoding="utf-8")


def render_result(result: dict[str, Any], meta: dict[str, Any], fmt: str = "summary") -> dict[str, Any]:
    comments = normalize_comments(result)
    day = meta.get("date") or date.today().isoformat()
    name = meta.get("change_name") or change_name(
        repo_basename=Path(str(meta.get("repo") or "repo")).name,
        mode=str(meta.get("mode") or "review"),
        branch=str(meta.get("branch") or ""),
        mr_iid=meta.get("mr_iid"),
        title=str(meta.get("title") or ""),
        commit=str(meta.get("commit") or ""),
    )
    merged_meta = {**meta, "date": day, "change_name": name}
    tally = counts(comments)
    if fmt == "comment":
        output = render_comment(merged_meta, result, comments)
    elif fmt == "full":
        output = render_full(merged_meta, result, comments)
    else:
        output = render_summary(merged_meta, comments, "", result)
    return {
        "format": fmt,
        "change_name": name,
        "date": day,
        "counts": tally,
        "missing_evidence": missing_evidence(comments),
        "output": output,
        "summary": render_summary(merged_meta, comments, "", result),
    }


def write_review(
    work_root: Path,
    result: dict[str, Any],
    meta: dict[str, Any],
    plan_text: str = "",
) -> dict[str, Any]:
    comments = normalize_comments(result)
    day = meta.get("date") or date.today().isoformat()
    name = meta.get("change_name") or change_name(
        repo_basename=Path(str(meta.get("repo") or "repo")).name,
        mode=str(meta.get("mode") or "review"),
        branch=str(meta.get("branch") or ""),
        mr_iid=meta.get("mr_iid"),
        title=str(meta.get("title") or ""),
        commit=str(meta.get("commit") or ""),
    )
    engine, provider, model = _extract_engine_llm(meta, result)
    merged_meta = {
        **meta,
        "date": day,
        "change_name": name,
        "engine": engine,
        "provider": provider,
        "model": model,
    }
    out_dir = work_root / "docs" / "reviews" / day / name
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / "raw.json"
    review_path = out_dir / "review.md"
    raw_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    review_path.write_text(render_full(merged_meta, result, comments), encoding="utf-8")
    doc_rel = f"docs/reviews/{day}/{name}/review.md"
    update_index(work_root / "docs" / "reviews", merged_meta, counts(comments), f"{day}/{name}/review.md")
    summary = render_summary(merged_meta, comments, doc_rel, result)
    (out_dir / "summary.md").write_text(summary, encoding="utf-8")

    plan_content = plan_text.strip() or str(meta.get("plan_markdown") or "").strip()
    plan_rel = ""
    if plan_content:
        (out_dir / "plan.md").write_text(plan_content + "\n", encoding="utf-8")
        plan_rel = f"docs/reviews/{day}/{name}/plan.md"

    payload: dict[str, Any] = {
        "out_dir": str(out_dir.relative_to(work_root)),
        "review": doc_rel,
        "raw": f"docs/reviews/{day}/{name}/raw.json",
        "summary": summary,
        "counts": counts(comments),
        "missing_evidence": missing_evidence(comments),
        "change_name": name,
        "date": day,
    }
    if plan_rel:
        payload["plan"] = plan_rel
    return payload


def _extract_tar_safely(tar_bytes: bytes, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as tf:
        for member in tf.getmembers():
            member_path = (dest_resolved / member.name).resolve()
            if not (member_path == dest_resolved or dest_resolved in member_path.parents):
                raise ReviewError(f"unsafe archive member path: {member.name}")
        if sys.version_info >= (3, 12):
            tf.extractall(dest_resolved, filter="data")
        else:
            tf.extractall(dest_resolved)


def _export_ref_to_dir(git_root: Path, ref: str, dest_dir: Path) -> str:
    target_ref = ref.strip()
    if not target_ref:
        raise ReviewError("ref is empty")
    commit_sha = git(["rev-parse", "--verify", "--quiet", f"{target_ref}^{{commit}}"], git_root, check=False)
    if not commit_sha:
        raise ReviewError(f"ref not found in {git_root}: {target_ref}")
    proc = subprocess.run(
        ["git", "-C", str(git_root), "archive", "--format=tar", commit_sha],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise ReviewError(f"git archive {target_ref} failed: {err}")
    _extract_tar_safely(proc.stdout, dest_dir)
    return commit_sha


def _mr_fetch_refspecs(kind: str, iid: int, target_branch: str) -> tuple[str, str, str]:
    target = target_branch.strip()
    if not target:
        raise ReviewError("target_branch is empty")
    if kind == "gitlab":
        ref_name = f"refs/code-review/mr-{iid}"
        head_spec = f"+merge-requests/{iid}/head:{ref_name}"
    elif kind == "github":
        ref_name = f"refs/code-review/pr-{iid}"
        head_spec = f"+pull/{iid}/head:{ref_name}"
    else:
        raise ReviewError(f"unsupported MR kind: {kind}")
    remote_spec = f"+refs/heads/{target}:refs/remotes/origin/{target}"
    return ref_name, remote_spec, head_spec


def _extract_gitlab_discussions(text: str) -> str:
    m = re.search(r"(?m)^-{4,}\s*\nDiscussions\s*\n-{4,}\s*\n?", text)
    body = text[m.end():].strip() if m else text.strip()
    if len(body) > 120_000:
        return body[:120_000] + "\n...[truncated]"
    return body


def _run_cli_checked(cmd: list[str], *, timeout: int = 30, stdin: str | None = None) -> str:
    cli = cmd[0]
    if not shutil.which(cli):
        raise ReviewError(f"{cli} CLI not found in PATH")
    try:
        proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise ReviewError(f"{cli} timed out after {timeout}s") from exc
    except OSError as exc:
        raise ReviewError(f"failed to run {cli}: {exc}") from exc
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise ReviewError(f"{cli} failed ({proc.returncode}): {err[:400]}")
    return proc.stdout or ""


def _fetch_mr_metadata(
    parsed: dict[str, Any],
    *,
    timeout: int = 30,
    with_discussions: bool = True,
) -> dict[str, Any]:
    kind = parsed["kind"]
    iid = str(parsed["iid"])
    host = parsed["host"]
    project = parsed["project"]
    if kind == "gitlab":
        repo_arg = f"https://{host}/{project}"
        raw_json = _run_cli_checked(["glab", "mr", "view", iid, "--repo", repo_arg, "-F", "json"], timeout=timeout)
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise ReviewError(f"failed to parse glab mr view JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ReviewError("unexpected glab mr view payload")
        raw_comments = ""
        if with_discussions:
            raw_comments = _run_cli_checked(["glab", "mr", "view", iid, "--repo", repo_arg, "-c"], timeout=timeout)
        diff_refs = data.get("diff_refs") if isinstance(data.get("diff_refs"), dict) else {}
        author_obj = data.get("author") if isinstance(data.get("author"), dict) else {}
        target_branch = str(data.get("target_branch") or "").strip()
        if not target_branch:
            raise ReviewError("could not determine target_branch from GitLab MR metadata")
        return {
            "title": str(data.get("title") or "").strip(),
            "state": str(data.get("state") or "").strip(),
            "draft": bool(data.get("draft")),
            "notes_count": data.get("user_notes_count"),
            "author": str(author_obj.get("username") or author_obj.get("name") or "").strip(),
            "source_branch": str(data.get("source_branch") or "").strip(),
            "target_branch": target_branch,
            "web_url": str(data.get("web_url") or parsed["url"]).strip(),
            "description": str(data.get("description") or "").strip(),
            "discussions": _extract_gitlab_discussions(raw_comments),
            "base_sha": str(diff_refs.get("base_sha") or "").strip(),
            "start_sha": str(diff_refs.get("start_sha") or "").strip(),
            "head_sha": str(diff_refs.get("head_sha") or data.get("sha") or "").strip(),
        }
    if kind == "github":
        repo_arg = project if host.lower() == "github.com" else f"https://{host}/{project}"
        raw_json = _run_cli_checked(
            [
                "gh",
                "pr",
                "view",
                iid,
                "--repo",
                repo_arg,
                "--json",
                "baseRefName,baseRefOid,headRefName,headRefOid,title,body,state,isDraft,url,author,comments,reviews",
            ],
            timeout=timeout,
        )
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise ReviewError(f"failed to parse gh pr view JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ReviewError("unexpected gh pr view payload")
        raw_comments = ""
        if with_discussions:
            raw_comments = _run_cli_checked(["gh", "pr", "view", iid, "--repo", repo_arg, "--comments"], timeout=timeout)
        author_obj = data.get("author") if isinstance(data.get("author"), dict) else {}
        target_branch = str(data.get("baseRefName") or "").strip()
        if not target_branch:
            raise ReviewError("could not determine baseRefName from GitHub PR metadata")
        discussions = raw_comments.strip()
        if len(discussions) > 120_000:
            discussions = discussions[:120_000] + "\n...[truncated]"
        return {
            "title": str(data.get("title") or "").strip(),
            "state": str(data.get("state") or "").strip(),
            "draft": bool(data.get("isDraft")),
            "notes_count": len(data.get("comments") or []) + len(data.get("reviews") or []),
            "author": str(author_obj.get("login") or author_obj.get("name") or "").strip(),
            "source_branch": str(data.get("headRefName") or "").strip(),
            "target_branch": target_branch,
            "web_url": str(data.get("url") or parsed["url"]).strip(),
            "description": str(data.get("body") or "").strip(),
            "discussions": discussions,
            "base_sha": str(data.get("baseRefOid") or "").strip(),
            "start_sha": str(data.get("baseRefOid") or "").strip(),
            "head_sha": str(data.get("headRefOid") or "").strip(),
        }
    raise ReviewError(f"unsupported MR kind: {kind}")


def _mr_state(mr_meta: dict[str, Any]) -> str:
    state = str(mr_meta.get("state") or "").strip().lower()
    return "open" if state in ("open", "opened") else (state or "unknown")


def _mr_notices(mr_meta: dict[str, Any]) -> list[str]:
    notices: list[str] = []
    state = _mr_state(mr_meta)
    if state != "open":
        notices.append(f"MR 状态为 {state}，先确认是否仍要审查")
    if mr_meta.get("draft"):
        notices.append("MR 是草稿，先确认是否现在审查")
    return notices


def _export_review_snapshot(
    git_root: Path,
    merge_base: str,
    to_ref: str,
    reviewable_files: list[dict[str, Any]],
    export_dir: Path,
) -> dict[str, Any]:
    root_out = export_dir.expanduser().resolve()
    root_out.mkdir(parents=True, exist_ok=True)
    diff_path = root_out / "diff.patch"
    diff_text = git(["diff", *GIT_DIFF_ARGS, f"{merge_base}..{to_ref}"], git_root, check=True, no_pager=True)
    if diff_text and not diff_text.endswith("\n"):
        diff_text += "\n"
    diff_path.write_text(diff_text, encoding="utf-8")

    files_dir = root_out / "files"
    files_dir.mkdir(parents=True, exist_ok=True)
    export_paths = [str(f["path"]) for f in reviewable_files if f.get("path") and f.get("status") != "D"]
    if export_paths:
        proc = subprocess.run(
            ["git", "-C", str(git_root), "archive", "--format=tar", to_ref, "--", *export_paths],
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            raise ReviewError(f"git archive {to_ref} failed: {err}")
        _extract_tar_safely(proc.stdout, files_dir)
    return {
        "dir": str(root_out),
        "diff_patch": str(diff_path),
        "files_dir": str(files_dir),
        "exported_files": export_paths,
    }


def prepare_mr(
    work_root: Path,
    url: str,
    *,
    repo: str = "",
    exclude: str = "",
    export_dir: str = "",
    meta_out: str = "",
    skip_fetch: bool = False,
    prefs_path: Path | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    parsed = parse_mr_url(url)
    resolved = resolve_repo(
        work_root,
        repo.strip() or parsed["repo_hint"],
        mr_url=url,
    )
    if resolved.get("ambiguous"):
        return {"mr": parsed, **resolved}
    git_root = Path(resolved["git_root_abs"])
    mr_meta = _fetch_mr_metadata(parsed, timeout=timeout)
    ref_name, remote_spec, head_spec = _mr_fetch_refspecs(
        parsed["kind"],
        parsed["iid"],
        mr_meta["target_branch"],
    )
    if not skip_fetch:
        git(["fetch", "origin", remote_spec, head_spec], git_root, check=True)

    from_ref = f"origin/{mr_meta['target_branch']}"
    preview = preview_changes(
        work_root,
        str(git_root),
        mode="range",
        from_ref=from_ref,
        to_ref=ref_name,
        exclude=exclude,
    )
    from_sha = git(["rev-parse", "--verify", "--quiet", from_ref], git_root, check=False)
    to_sha = git(["rev-parse", "--verify", "--quiet", ref_name], git_root, check=False)
    probed = probe_engines(prefs_path or default_prefs_path(""))

    repo_name = Path(parsed["project"]).name
    payload: dict[str, Any] = {
        "notices": _mr_notices(mr_meta),
        "mr": {**parsed, **mr_meta},
        "repo": resolved,
        "refs": {
            "from": from_ref,
            "to": ref_name,
            "merge_base": preview.get("merge_base", ""),
            "from_sha": from_sha,
            "to_sha": to_sha,
            "fetch_refspecs": [remote_spec, head_spec],
        },
        "preview": preview,
        "probe": probed,
    }
    if export_dir.strip():
        mb = preview.get("merge_base") or from_ref
        payload["snapshot"] = _export_review_snapshot(
            git_root,
            mb,
            ref_name,
            preview.get("reviewable_files") or [],
            Path(export_dir.strip()),
        )
    if meta_out.strip():
        review_meta = {
            "repo": repo_name,
            "mode": "range",
            "change_name": change_name(
                repo_basename=repo_name, mode="mr", mr_iid=parsed["iid"], title=mr_meta["title"]
            ),
            "date": date.today().isoformat(),
            "branch": mr_meta["source_branch"],
            "default_branch": mr_meta["target_branch"],
            "from": from_ref,
            "to": ref_name,
            "merge_base": preview.get("merge_base", ""),
            "reviewed_sha": to_sha,
            "notes_count": mr_meta.get("notes_count"),
            "mr_url": mr_meta["web_url"],
            "mr_iid": parsed["iid"],
            "title": mr_meta["title"],
            "guidelines": preview.get("guidelines") or [],
        }
        _save_json(Path(meta_out.strip()).expanduser(), review_meta)
        payload["meta_file"] = meta_out.strip()
    return payload


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _resolve_mr_repo(work_root: Path, parsed: dict[str, Any], repo: str = "") -> Path:
    resolved = resolve_repo(work_root, repo.strip() or parsed["repo_hint"], mr_url=parsed["url"])
    if resolved.get("ambiguous"):
        raise ReviewError(f"ambiguous repo, pass --repo: {resolved.get('candidates')}")
    return Path(resolved["git_root_abs"])


def _has_commit(git_root: Path, sha: str) -> bool:
    return bool(sha and git(["rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"], git_root, check=False))


def _changed_names(git_root: Path, old: str, new: str) -> set[str]:
    out = git(["-c", "core.quotepath=false", "diff", *GIT_DIFF_ARGS, "--name-only", f"{old}..{new}"], git_root)
    return {ln for ln in out.splitlines() if ln}


def _mr_base(git_root: Path, current: dict[str, Any]) -> str:
    """Merge base of the current MR head; empty when unknown or already contained in the target branch."""
    base, head = current.get("base_sha") or "", current["head_sha"]
    if not (_has_commit(git_root, base) and _has_commit(git_root, head)):
        return ""
    merge_base = git(["merge-base", base, head], git_root, check=False)
    return "" if merge_base == head else merge_base


def _mr_delta(git_root: Path, meta: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """What the MR itself changed between the reviewed SHA and the current head (target-branch churn removed)."""
    old, new = str(meta["reviewed_sha"]), current["head_sha"]
    if not (_has_commit(git_root, old) and _has_commit(git_root, new)):
        return {"available": False, "reason": "reviewed or current commit is missing locally; review the full MR diff again"}
    names = _changed_names(git_root, old, new)
    old_base = str(meta.get("merge_base") or "")
    new_base = _mr_base(git_root, current)
    if _has_commit(git_root, old_base) and new_base:
        names &= _changed_names(git_root, old_base, old) | _changed_names(git_root, new_base, new)
    return {
        "available": True,
        "range": f"{old}..{new}",
        "rewritten": git(["merge-base", old, new], git_root, check=False) != git(["rev-parse", old], git_root),
        "commits": git(["log", "--oneline", "--no-decorate", "-n", "50", f"{old}..{new}"], git_root).splitlines(),
        "changed_files": sorted(names),
    }


def check_mr(
    work_root: Path,
    meta: dict[str, Any],
    *,
    result: dict[str, Any] | None = None,
    repo: str = "",
    timeout: int = 30,
) -> dict[str, Any]:
    """Compare the reviewed SHA with the live MR. verdict: fresh | stale | merged | closed | ..."""
    reviewed = str(meta.get("reviewed_sha") or "").strip()
    if not meta.get("mr_url") or not re.fullmatch(r"[0-9a-f]{40}", reviewed):
        raise ReviewError("meta needs mr_url and a full 40-char reviewed_sha (use prepare-mr --meta-out)")
    parsed = parse_mr_url(str(meta["mr_url"]))
    current = _fetch_mr_metadata(parsed, timeout=timeout, with_discussions=False)
    head = current["head_sha"]
    if not head:
        raise ReviewError("could not determine the current MR head SHA")
    state = _mr_state(current)
    payload: dict[str, Any] = {
        "verdict": "stale" if head != reviewed else ("fresh" if state == "open" else state),
        "state": state,
        "reviewed_sha": reviewed,
        "head_sha": head,
        "base_sha": current.get("base_sha") or "",
        "notices": _mr_notices(current),
    }
    old_notes, new_notes = meta.get("notes_count"), current.get("notes_count")
    if isinstance(old_notes, int) and isinstance(new_notes, int) and new_notes > old_notes:
        payload["new_notes"] = new_notes - old_notes
        payload["notices"].append(f"审查期间新增 {new_notes - old_notes} 条讨论，先读完再定稿，去掉重复项")
    if head != reviewed:
        git_root = _resolve_mr_repo(work_root, parsed, repo)
        _, remote_spec, head_spec = _mr_fetch_refspecs(parsed["kind"], parsed["iid"], current["target_branch"])
        git(["fetch", "origin", remote_spec, head_spec], git_root)
        delta = _mr_delta(git_root, meta, current)
        payload["delta"] = delta
        comments = normalize_comments(result or {})
        touched = set(delta.get("changed_files") or [])
        payload["recheck"] = [
            f"{i}. [{c['priority']}] {_title(c)} — {_line_ref(c)}"
            for i, c in enumerate(comments, 1)
            if not delta["available"] or c.get("path") in touched
        ]
    return payload


def _api_json(
    parsed: dict[str, Any],
    method: str,
    endpoint: str,
    body: dict[str, Any] | None = None,
    *,
    timeout: int = 30,
) -> dict[str, Any]:
    # JSON over stdin keeps the text out of argv and avoids the CLI's `@file` / scalar coercion on fields.
    cli = "glab" if parsed["kind"] == "gitlab" else "gh"
    cmd = [cli, "api", "--hostname", parsed["host"], "--method", method, endpoint]
    stdin = None
    if body is not None:
        cmd += ["--header", "Content-Type: application/json", "--input", "-"]
        stdin = json.dumps(body, ensure_ascii=False)
    raw = _run_cli_checked(cmd, timeout=timeout, stdin=stdin)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ReviewError(f"unexpected {cli} api response from {endpoint}: {raw[:200]}") from exc
    if not isinstance(data, dict):
        raise ReviewError(f"unexpected {cli} api response from {endpoint}")
    return data


def _added_lines(git_root: Path, base: str, head: str) -> dict[str, dict[str, Any]]:
    """path -> {old_path, lines}: lines added by the MR, the only ones inline comments can anchor to."""
    out = git(
        ["-c", "core.quotepath=false", "diff", *GIT_DIFF_ARGS, "-M", "-U0",
         "--src-prefix=a/", "--dst-prefix=b/", f"{base}..{head}"],
        git_root,
        no_pager=True,
    )
    files: dict[str, dict[str, Any]] = {}
    old_path, entry, remaining = "", None, 0
    for line in out.splitlines():
        if remaining > 0 and line[:1] in ("+", "-"):
            remaining -= 1
            continue
        if line.startswith("diff --git "):
            entry = None
        elif line.startswith("--- "):
            old_path = line[4:].rstrip("\t").removeprefix("a/")
        elif line.startswith("+++ b/"):
            path = line[6:].rstrip("\t")
            entry = files.setdefault(path, {"old_path": path if old_path == "/dev/null" else old_path, "lines": set()})
        else:
            m = re.match(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            if m:
                removed, start, added = int(m.group(1) or 1), int(m.group(2)), int(m.group(3) or 1)
                remaining = removed + added
                if entry is not None:
                    entry["lines"].update(range(start, start + added))
    return files


def _inline_requests(
    parsed: dict[str, Any],
    git_root: Path,
    current: dict[str, Any],
    comments: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    base, head = current["base_sha"], current["head_sha"]
    merge_base = _mr_base(git_root, current)
    if not merge_base:
        raise ReviewError("cannot compute the MR diff locally for inline comments; use --target mr")
    added = _added_lines(git_root, merge_base, head)
    requests: list[dict[str, Any]] = []
    unanchored: list[str] = []
    for comment in comments:
        path = str(comment.get("path") or "")
        start = int(comment.get("start_line") or 0)
        end = max(start, int(comment.get("end_line") or 0))
        entry = added.get(path) or {"old_path": path, "lines": set()}
        line = next((n for n in range(start, end + 1) if n in entry["lines"]), 0)
        label = f"[{comment['priority']}] {_title(comment)} — {_line_ref(comment)}"
        if not line:
            unanchored.append(label)
            continue
        text = "\n".join(_comment_finding(comment, f"[{comment['priority']}]")).rstrip() + "\n"
        if parsed["kind"] == "gitlab":
            position = {
                "position_type": "text",
                "base_sha": base,
                "start_sha": current["start_sha"] or base,
                "head_sha": head,
                "old_path": entry["old_path"],
                "new_path": path,
                "new_line": line,
            }
            body: dict[str, Any] = {"body": text, "position": position}
        else:
            body = {"body": text, "commit_id": head, "path": path, "line": line, "side": "RIGHT"}
        requests.append({"label": label, "body": body})
    return requests, unanchored


def _publish_endpoints(parsed: dict[str, Any], target: str, sha: str) -> tuple[str, str]:
    """(POST endpoint, readback endpoint prefix) for one comment."""
    iid = parsed["iid"]
    if parsed["kind"] == "gitlab":
        project = f"projects/{quote(parsed['project'], safe='')}"
        post = {
            "mr": f"{project}/merge_requests/{iid}/notes",
            "commit": f"{project}/repository/commits/{sha}/discussions",
            "inline": f"{project}/merge_requests/{iid}/discussions",
        }[target]
        return post, post
    repo = f"repos/{parsed['project']}"
    return {
        "mr": (f"{repo}/issues/{iid}/comments", f"{repo}/issues/comments"),
        "commit": (f"{repo}/commits/{sha}/comments", f"{repo}/comments"),
        "inline": (f"{repo}/pulls/{iid}/comments", f"{repo}/pulls/comments"),
    }[target]


def _response_body(data: dict[str, Any]) -> str:
    notes = data.get("notes")
    source = notes[0] if isinstance(notes, list) and notes else data
    return str(source.get("body") or "").replace("\r\n", "\n").strip()


def publish_review(
    work_root: Path,
    result: dict[str, Any],
    meta: dict[str, Any],
    *,
    target: str,
    confirmed: bool = False,
    allow_closed: bool = False,
    denylist: list[str] | None = None,
    repo: str = "",
    timeout: int = 30,
) -> dict[str, Any]:
    """Preview (default) or post the review, then read every posted comment back."""
    rendered = render_result(result, meta, "comment")
    if rendered["missing_evidence"]:
        raise ReviewError(f"P0/P1 findings lack evidence.level/detail: {rendered['missing_evidence']}")
    check = check_mr(work_root, meta, result=result, repo=repo, timeout=timeout)
    payload: dict[str, Any] = {"target": target, "mr_url": meta["mr_url"], "published": False, "check": check}
    if check["verdict"] == "stale":
        return {**payload, "blocked": "MR 有新提交：先重核 check.recheck 与 check.delta，再发布"}
    if check["verdict"] != "fresh" and not allow_closed:
        return {**payload, "blocked": f"MR 状态为 {check['state']}：用户仍要发布时加 --allow-closed"}

    parsed = parse_mr_url(str(meta["mr_url"]))
    unanchored: list[str] = []
    if target == "inline":
        current = _fetch_mr_metadata(parsed, timeout=timeout, with_discussions=False)
        if current["head_sha"] != check["head_sha"]:
            return {**payload, "blocked": "MR 刚有新提交：重新运行 check-mr"}
        git_root = _resolve_mr_repo(work_root, parsed, repo)
        requests, unanchored = _inline_requests(parsed, git_root, current, normalize_comments(result))
    else:
        requests = [{"label": target, "body": {"body": rendered["output"]}}]
    for req in requests:
        assert_comment_allowed(req["body"]["body"], denylist or [])
    post_ep, read_ep = _publish_endpoints(parsed, target, check["reviewed_sha"])
    payload.update({"endpoint": post_ep, "unanchored": unanchored})
    if not requests:
        return {**payload, "blocked": "没有可挂到 diff 新增行的条目：改用 --target mr"}
    if not confirmed:
        return {**payload, "dry_run": True, "requests": requests}

    posted: list[dict[str, Any]] = []
    for req in requests:
        try:
            created = _api_json(parsed, "POST", post_ep, req["body"], timeout=timeout)
            comment_id = created.get("id")
            if not comment_id:
                raise ReviewError(f"no id in response from {post_ep}")
            readback = _api_json(parsed, "GET", f"{read_ep}/{comment_id}", timeout=timeout)
        except ReviewError as exc:
            pending = [r["label"] for r in requests[len(posted):]]
            return {
                **payload,
                "posted": posted,
                "pending": pending,
                "blocked": f"{exc}；第一条 pending 可能已写入，先到页面核对再重试，避免重复评论",
            }
        posted.append(
            {
                "label": req["label"],
                "id": comment_id,
                "url": created.get("html_url") or "",
                "verified": _response_body(readback) == req["body"]["body"].strip(),
            }
        )
    return {**payload, "published": bool(posted), "posted": posted}


def _reuse_local_go_sums(git_root: Path, export_dir: Path) -> list[str]:
    reused: list[str] = []
    for root, dirs, files in os.walk(export_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if "go.mod" not in files:
            continue
        rel_dir = Path(root).relative_to(export_dir)
        exported_sum = Path(root) / "go.sum"
        if exported_sum.exists():
            continue
        local_sum = git_root / rel_dir / "go.sum"
        if local_sum.is_file():
            shutil.copy2(local_sum, exported_sum)
            rel_sum = (rel_dir / "go.sum").as_posix() if rel_dir != Path(".") else "go.sum"
            reused.append(rel_sum)
    return sorted(reused)


def _local_go_mod_caches() -> list[Path]:
    """Module download caches on this machine; a sandboxed GOMODCACHE is often empty while the user's is full."""
    try:
        proc = subprocess.run(["go", "env", "GOMODCACHE", "GOPATH"], capture_output=True, text=True, timeout=10, check=False)
        mod_cache, gopath = (proc.stdout.splitlines() + ["", ""])[:2]
    except (OSError, subprocess.TimeoutExpired):
        mod_cache, gopath = "", ""
    roots = [mod_cache, *(f"{p}/pkg/mod" for p in gopath.split(os.pathsep) if p)]
    roots += [str(Path.home() / d / "pkg" / "mod") for d in ("go", ".go")]
    return [Path(r) for r in _dedupe(roots) if (Path(r) / "cache" / "download").is_dir()]


def _go_test_env(git_root: Path, ref: str, *, allow_network: bool) -> dict[str, str]:
    env = dict(os.environ)
    # An untracked go.sum may be stale or absent, so let go complete it inside the export. With a tracked
    # go.sum the default read-only mode stays: a missing entry is then a real defect of the MR.
    # Workspace and vendor builds reject -mod=mod.
    if not git(["ls-tree", "--name-only", ref, "go.sum", "go.work", "vendor"], git_root):
        env["GOFLAGS"] = f"{env.get('GOFLAGS', '')} -mod=mod".strip()
    if not allow_network:
        # GONOPROXY=none routes private modules through GOPROXY too, which is only safe because the
        # chain is local files and then `off`. Never append a network proxy here.
        caches = [(c / "cache" / "download").as_uri() for c in _local_go_mod_caches()]
        env.update(GOPROXY=",".join([*caches, "off"]), GONOPROXY="none", GOSUMDB="off")
    return env


def _kill_group(pgid: int) -> None:
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _run_test_cmd(cmd: list[str], cwd: Path, timeout: int, env: dict[str, str] | None) -> tuple[int, str, bool]:
    """Run in its own process group: on timeout the test binaries spawned by `go test` must die too,
    otherwise they keep the output pipe open and the timeout never takes effect."""
    try:
        proc = subprocess.Popen(
            cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True
        )
    except OSError as exc:
        raise ReviewError(f"failed to execute test command {' '.join(cmd)}: {exc}") from exc
    timed_out = False
    try:
        raw, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_group(proc.pid)
        raw, _ = proc.communicate()
    except BaseException:
        _kill_group(proc.pid)
        raise
    out = raw.decode("utf-8", errors="replace")
    if timed_out:
        return 124, out + f"\n[way2cr] timed out after {timeout}s\n", True
    return proc.returncode, out, False


def _classify_outcome(
    parsed: dict[str, Any], raw_out: str, exit_code: int, timed_out: bool, timeout: int
) -> tuple[str, str]:
    """passed | failed | inconclusive. Only real test/compile failures count as failed."""
    if exit_code == 0 and not timed_out:
        return "passed", ""
    env_errors = [ln.strip() for ln in raw_out.splitlines() if ENV_ERROR_RE.search(ln)]
    reason = f"{timeout}s 内未跑完" if timed_out else (f"环境或依赖问题：{env_errors[0][:200]}" if env_errors else "")
    if parsed["failed_packages"] or parsed["failed_tests"] or parsed["compile_errors"]:
        return "failed", reason
    return ("inconclusive", reason) if reason else ("failed", "")


def _parse_test_output(output: str, exit_code: int) -> dict[str, Any]:
    packages: list[dict[str, str]] = []
    failed_tests: list[dict[str, Any]] = []
    compile_errors: list[dict[str, Any]] = []

    lines = output.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        m_ok = re.match(r"^ok\s+(\S+)\s*(.*)$", line)
        if m_ok:
            packages.append({"package": m_ok.group(1), "status": "ok", "detail": m_ok.group(2).strip()})
            idx += 1
            continue
        m_skip = re.match(r"^\?\s+(\S+)\s*(.*)$", line)
        if m_skip:
            packages.append({"package": m_skip.group(1), "status": "no_tests", "detail": m_skip.group(2).strip()})
            idx += 1
            continue
        m_fail = re.match(r"^FAIL\s+(\S+)\s*(.*)$", line)
        if m_fail:
            packages.append({"package": m_fail.group(1), "status": "fail", "detail": m_fail.group(2).strip()})
            idx += 1
            continue
        m_test = re.match(r"^---\s+FAIL:\s+(\S+)\s*(.*)$", line)
        if m_test:
            snippet: list[str] = []
            j = idx + 1
            while j < len(lines) and len(snippet) < 6:
                nxt = lines[j]
                if re.match(r"^(===|---|FAIL\s+|ok\s+|\?\s+|#\s+)", nxt):
                    break
                if nxt.strip():
                    snippet.append(nxt.strip())
                j += 1
            if len(failed_tests) < 30:
                failed_tests.append(
                    {
                        "name": m_test.group(1),
                        "detail": m_test.group(2).strip(),
                        "snippet": snippet,
                    }
                )
            idx += 1
            continue
        m_pkg_err = re.match(r"^#\s+(\S+)\s*$", line)
        if m_pkg_err:
            err_lines: list[str] = []
            j = idx + 1
            while j < len(lines) and len(err_lines) < 10:
                nxt = lines[j]
                if re.match(r"^(FAIL\s+|ok\s+|\?\s+|#\s+|---\s+)", nxt):
                    break
                if nxt.strip():
                    err_lines.append(nxt.rstrip())
                j += 1
            if err_lines and len(compile_errors) < 20:
                compile_errors.append({"package": m_pkg_err.group(1), "lines": err_lines})
            idx = j
            continue
        idx += 1

    # A package that never got to run because of the environment says nothing about the code.
    env_errors = [e for e in compile_errors if any(ENV_ERROR_RE.search(ln) for ln in e["lines"])]
    env_failed = _dedupe([e["package"].removesuffix("_test") for e in env_errors])
    compile_errors = [e for e in compile_errors if e not in env_errors]
    # A full disk usually breaks a dependency; go then marks every dependent package as "[build failed]".
    if not compile_errors and any(DISK_FULL_RE.search(ln) for ln in lines):
        unbuilt = [p["package"] for p in packages if p["detail"] in ("[build failed]", "[setup failed]")]
        env_failed = _dedupe([*env_failed, *unbuilt])
    failed_packages = [p["package"] for p in packages if p["status"] == "fail" and p["package"] not in env_failed]
    passed_packages = [p["package"] for p in packages if p["status"] == "ok"]
    no_test_packages = [p["package"] for p in packages if p["status"] == "no_tests"]

    failure_summary: list[str] = []
    for err in compile_errors:
        failure_summary.append(f"[build] {err['package']}: {' | '.join(err['lines'][:3])}")
    for ft in failed_tests:
        tail = f" ({'; '.join(ft['snippet'][:2])})" if ft["snippet"] else ""
        failure_summary.append(f"[test] {ft['name']} {ft['detail']}{tail}".strip())
    if not failure_summary and exit_code != 0:
        non_empty = [ln.strip() for ln in lines if ln.strip()]
        failure_summary = non_empty[-20:]

    return {
        "packages": packages,
        "failed_packages": failed_packages,
        "env_failed_packages": env_failed,
        "passed_packages": passed_packages,
        "no_test_packages": no_test_packages,
        "failed_tests": failed_tests,
        "compile_errors": compile_errors,
        "failure_summary": failure_summary[:30],
    }


def _read_go_module_path(export_dir: Path) -> str:
    gomod = export_dir / "go.mod"
    if not gomod.is_file():
        return ""
    try:
        for line in gomod.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^\s*module\s+(\S+)", line)
            if m:
                return m.group(1).strip().strip('"')
    except OSError:
        return ""
    return ""


def _diff_changed_files(git_root: Path, base_ref: str, ref: str) -> tuple[str, list[str]]:
    mb = git(["merge-base", base_ref, ref], git_root, check=False) or base_ref
    out = git(["diff", *GIT_DIFF_ARGS, "--name-only", f"{mb}..{ref}"], git_root, check=False, no_pager=True)
    return mb, [ln.strip() for ln in out.splitlines() if ln.strip()]


def _changed_go_packages(module_path: str, changed_files: list[str], export_dir: Path) -> dict[str, list[str]]:
    if not module_path:
        return {}
    pkg_files: dict[str, list[str]] = {}
    for rel in changed_files:
        if not rel.endswith(".go"):
            continue
        parent = Path(rel).parent
        rel_dir = "." if str(parent) in ("", ".") else parent.as_posix()
        target_dir = export_dir if rel_dir == "." else (export_dir / rel_dir)
        if not target_dir.is_dir():
            continue
        pkg = module_path if rel_dir == "." else f"{module_path}/{rel_dir}"
        pkg_files.setdefault(pkg, []).append(rel)
    return {pkg: sorted(set(files)) for pkg, files in pkg_files.items()}


def _extract_changed_go_tests(
    git_root: Path,
    merge_base: str,
    ref: str,
    export_dir: Path,
    rel_files: list[str],
) -> list[str]:
    found: list[str] = []
    for rel in rel_files:
        if not rel.endswith("_test.go"):
            continue
        fpath = export_dir / rel
        if not fpath.is_file():
            continue
        diff_out = git(
            ["diff", *GIT_DIFF_ARGS, "-U0", f"{merge_base}..{ref}", "--", rel],
            git_root,
            check=False,
            no_pager=True,
        )
        changed_ranges: list[tuple[int, int]] = []
        for line in diff_out.splitlines():
            m = re.match(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,(\d+))?\s+@@", line)
            if not m:
                continue
            start = int(m.group(1))
            count = 1 if m.group(2) is None else int(m.group(2))
            if count > 0:
                changed_ranges.append((start, start + count - 1))
        if not changed_ranges:
            continue

        file_lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
        top_funcs: list[tuple[int, str | None]] = []
        for idx, line in enumerate(file_lines, 1):
            m_test = re.match(r"^func\s+(Test[A-Za-z0-9_]+)\s*\(", line)
            if m_test:
                top_funcs.append((idx, m_test.group(1)))
            elif re.match(r"^func\s+", line):
                top_funcs.append((idx, None))
        for pos, (start_ln, name) in enumerate(top_funcs):
            if not name:
                continue
            end_ln = (top_funcs[pos + 1][0] - 1) if pos + 1 < len(top_funcs) else len(file_lines)
            if any(not (r_end < start_ln or r_start > end_ln) for r_start, r_end in changed_ranges):
                found.append(name)
    return _dedupe(found)


def _run_targeted_go_tests(
    export_dir: Path,
    *,
    pkg: str,
    rel_dir: str,
    test_names: list[str],
    timeout: int,
    log_path: Path | None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    rel_arg = "." if rel_dir == "." else f"./{rel_dir}"
    pattern = "^(" + "|".join(re.escape(name) for name in test_names) + ")$"
    cmd = ["go", "test", "-count=1", "-run", pattern, rel_arg]
    exit_code, raw_out, timed_out = _run_test_cmd(cmd, export_dir, timeout, env)

    if log_path is not None:
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"\n=== [way2cr targeted rerun: {pkg}] ===\n$ {' '.join(cmd)}\n{raw_out}\n")
    parsed = _parse_test_output(raw_out, exit_code)
    outcome, reason = _classify_outcome(parsed, raw_out, exit_code, timed_out, timeout)
    return {
        "package": pkg,
        "rel_dir": rel_dir,
        "targeted_tests": test_names,
        "command": " ".join(cmd),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "status": "unverified" if outcome == "inconclusive" else outcome,
        "inconclusive_reason": reason,
        "failed_tests": [t["name"] for t in parsed["failed_tests"]],
        "failure_summary": parsed["failure_summary"][:10],
    }


def _run_single_ref_test(
    git_root: Path,
    ref: str,
    *,
    label: str,
    cmd_str: str = "",
    timeout: int = 300,
    log_dir: Path | None = None,
    keep_dir: bool = False,
    _retain_dir: bool = False,
    go_packages: list[str] | None = None,
    allow_network: bool = False,
) -> dict[str, Any]:
    tmp_root = Path(tempfile.gettempdir())
    export_dir = Path(tempfile.mkdtemp(prefix=f"way2cr-test-{slugify(label, 16)}-", dir=str(tmp_root)))
    log_root = (log_dir or tmp_root).resolve()
    log_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_root / f"way2cr-test-{slugify(label, 16)}-{stamp}-{os.getpid()}.log"
    retained = False

    try:
        commit_sha = _export_ref_to_dir(git_root, ref, export_dir)
        reused_files = _reuse_local_go_sums(git_root, export_dir)
        is_go = (export_dir / "go.mod").is_file()
        env = _go_test_env(git_root, commit_sha, allow_network=allow_network) if is_go else None
        gomod_before = (export_dir / "go.mod").read_bytes() if is_go else b""
        if cmd_str.strip():
            cmd = shlex.split(cmd_str.strip())
        elif (export_dir / "go.mod").is_file():
            present = [p for p in go_packages or [] if any((export_dir / p).glob("*.go"))]
            if label == "base" and go_packages and not present:
                return {"ref": ref, "commit": commit_sha, "skipped": True, "reason": "变更包在该 ref 上不存在",
                        "outcome": "passed", "failed_packages": [], "failed_tests": []}
            cmd = ["go", "test", *(present or ["./..."])]
        else:
            raise ReviewError(f"cannot infer test command in {export_dir}; specify --cmd")

        exit_code, raw_out, timed_out = _run_test_cmd(cmd, export_dir, timeout, env)

        log_path.write_text(raw_out, encoding="utf-8")
        parsed = _parse_test_output(raw_out, exit_code)
        outcome, reason = _classify_outcome(parsed, raw_out, exit_code, timed_out, timeout)
        result: dict[str, Any] = {
            "ref": ref,
            "commit": commit_sha,
            "command": " ".join(cmd),
            "exit_code": exit_code,
            "timed_out": timed_out,
            "passed": exit_code == 0 and not timed_out,
            "outcome": outcome,
            "inconclusive_reason": reason,
            "gomod_changed": is_go and (export_dir / "go.mod").read_bytes() != gomod_before,
            "log_file": str(log_path),
            "reused_files": reused_files,
            **parsed,
        }
        if keep_dir:
            result["export_dir"] = str(export_dir)
            retained = True
        elif _retain_dir:
            result["_export_dir"] = str(export_dir)
            retained = True
        return result
    finally:
        if not retained and export_dir.exists():
            shutil.rmtree(export_dir, ignore_errors=True)


def _changed_go_dirs(git_root: Path, base_ref: str, ref: str) -> list[str]:
    """Changed packages of the root module as `./dir`; empty (= run everything) when none can be scoped."""
    tree = set(git(["ls-tree", "-r", "--name-only", ref], git_root).splitlines())
    nested = [str(Path(p).parent) for p in tree if p.endswith("/go.mod")]
    if "go.mod" not in tree:
        return []
    dirs = set()
    for rel in _diff_changed_files(git_root, base_ref, ref)[1]:
        parent = Path(rel).parent.as_posix()
        in_nested = any(parent == n or parent.startswith(f"{n}/") for n in nested)
        ignored = any(part == "testdata" or part[:1] in ("_", ".") for part in Path(rel).parent.parts)
        if rel.endswith(".go") and not in_nested and not ignored and any(
            p.endswith(".go") and Path(p).parent.as_posix() == parent for p in tree
        ):
            dirs.add("." if parent == "." else f"./{parent}")
    return sorted(dirs)


def test_mr(
    work_root: Path,
    raw_repo: str,
    *,
    ref: str,
    base_ref: str = "",
    cmd: str = "",
    timeout: int = 300,
    log_dir: str = "",
    keep_dir: bool = False,
    always_run_base: bool = False,
    scope: str = "auto",
    allow_network: bool = False,
    expected_project: str = "",
    expected_host: str = "",
    mr_url: str = "",
) -> dict[str, Any]:
    resolved = resolve_repo(
        work_root,
        raw_repo,
        expected_project=expected_project,
        expected_host=expected_host,
        mr_url=mr_url,
    )
    if resolved.get("ambiguous"):
        return resolved
    git_root = Path(resolved["git_root_abs"])
    log_root = Path(log_dir).expanduser() if log_dir.strip() else None
    b_ref = base_ref.strip()
    retain_target = bool(b_ref and not cmd.strip())
    go_packages: list[str] = []
    if scope != "all" and retain_target:
        go_packages = _changed_go_dirs(git_root, b_ref, ref)

    target_res = _run_single_ref_test(
        git_root,
        ref,
        label="mr",
        cmd_str=cmd,
        timeout=timeout,
        log_dir=log_root,
        keep_dir=keep_dir,
        _retain_dir=retain_target,
        go_packages=go_packages,
        allow_network=allow_network,
    )
    retained_dir_raw = target_res.pop("_export_dir", "") or target_res.get("export_dir", "")
    target_export_dir = Path(retained_dir_raw) if retained_dir_raw else None

    try:
        payload: dict[str, Any] = {
            **resolved,
            "scope": "changed" if go_packages else ("custom" if cmd.strip() else "all"),
            "target": target_res,
        }
        inconclusive = target_res["outcome"] == "inconclusive"
        if not b_ref:
            payload["status"] = "inconclusive" if inconclusive else ("pass" if target_res["passed"] else "fail")
            return payload
        if inconclusive:
            payload["base"] = {"ref": b_ref, "skipped": True, "reason": "target ref inconclusive"}
            payload["status"] = "inconclusive"
            payload["inconclusive_reason"] = target_res["inconclusive_reason"]
            return payload

        if target_res["passed"] and not always_run_base:
            payload["base"] = {"ref": b_ref, "skipped": True, "reason": "target ref passed"}
            payload["comparison"] = {
                "new_failures": [],
                "preexisting_failures": [],
                "fixed_in_mr": [],
                "new_failed_tests": [],
                "preexisting_failed_tests": [],
                "masked_changed_packages": [],
                "unverified_changed_packages": [],
            }
            payload["status"] = "pass"
            return payload

        base_res = _run_single_ref_test(
            git_root,
            b_ref,
            label="base",
            cmd_str=cmd,
            timeout=timeout,
            log_dir=log_root,
            keep_dir=keep_dir,
            go_packages=go_packages,
            allow_network=allow_network,
        )
        target_fail_pkgs = set(target_res["failed_packages"])
        base_fail_pkgs = set(base_res["failed_packages"])
        target_fail_tests = {t["name"] for t in target_res["failed_tests"]}
        base_fail_tests = {t["name"] for t in base_res["failed_tests"]}

        new_failures = sorted(target_fail_pkgs - base_fail_pkgs)
        preexisting_failures = sorted(target_fail_pkgs & base_fail_pkgs)
        fixed_in_mr = sorted(base_fail_pkgs - target_fail_pkgs)
        new_failed_tests = sorted(target_fail_tests - base_fail_tests)
        preexisting_failed_tests = sorted(target_fail_tests & base_fail_tests)

        masked_entries: list[dict[str, Any]] = []
        unverified_changed_packages: list[str] = []
        targeted_failed_pkgs: list[str] = []
        targeted_failed_tests: list[str] = []

        if not cmd.strip() and target_export_dir and target_export_dir.is_dir() and preexisting_failures:
            mod_path = _read_go_module_path(target_export_dir)
            if mod_path:
                mb, changed_files = _diff_changed_files(git_root, b_ref, ref)
                changed_pkg_map = _changed_go_packages(mod_path, changed_files, target_export_dir)
                masked_pkgs = sorted(set(changed_pkg_map) & set(preexisting_failures))
                log_file_path = Path(target_res["log_file"]) if target_res.get("log_file") else None
                for pkg in masked_pkgs:
                    rel_dir = "." if pkg == mod_path else pkg[len(mod_path) + 1:]
                    test_names = _extract_changed_go_tests(
                        git_root,
                        mb,
                        ref,
                        target_export_dir,
                        changed_pkg_map[pkg],
                    )
                    if test_names:
                        rerun = _run_targeted_go_tests(
                            target_export_dir,
                            pkg=pkg,
                            rel_dir=rel_dir,
                            test_names=test_names,
                            timeout=timeout,
                            log_path=log_file_path,
                            env=_go_test_env(git_root, ref, allow_network=allow_network),
                        )
                        masked_entries.append(rerun)
                        if rerun["status"] == "failed":
                            targeted_failed_pkgs.append(pkg)
                            if rerun["failed_tests"]:
                                targeted_failed_tests.extend(rerun["failed_tests"])
                            else:
                                targeted_failed_tests.append(f"{pkg} (targeted)")
                        elif rerun["status"] == "unverified":
                            unverified_changed_packages.append(pkg)
                    else:
                        unverified_changed_packages.append(pkg)
                        masked_entries.append(
                            {
                                "package": pkg,
                                "rel_dir": rel_dir,
                                "targeted_tests": [],
                                "status": "unverified",
                                "failure_summary": [],
                            }
                        )

        if targeted_failed_pkgs:
            new_failures = sorted(set(new_failures) | set(targeted_failed_pkgs))
        if targeted_failed_tests:
            new_failed_tests = sorted(set(new_failed_tests) | set(targeted_failed_tests))

        # Failures the base run never got to confirm or rule out are not the MR's fault by default.
        base_incomplete = (
            base_res.get("timed_out")
            or base_res["outcome"] == "inconclusive"
            or bool(set(base_res.get("env_failed_packages") or []) & set(new_failures))
        )
        unattributed: list[str] = []
        if target_res["passed"]:
            status = "pass"
        elif base_incomplete and not targeted_failed_pkgs and (new_failures or new_failed_tests or not preexisting_failures):
            status = "inconclusive"
            payload["inconclusive_reason"] = f"基线没有完整结果，失败无法归因（{base_res['inconclusive_reason']}）"
            unattributed = [*new_failures, *new_failed_tests]
            new_failures, new_failed_tests = [], []
        elif new_failures or new_failed_tests:
            status = "new_failures"
        elif not preexisting_failures and not preexisting_failed_tests:
            # Output of a custom command could not be parsed; only the exit codes can be compared.
            status = "new_failures" if base_res["outcome"] == "passed" else "inconclusive"
            if status == "inconclusive":
                payload["inconclusive_reason"] = "两个版本都失败，且输出无法解析到具体用例"
        elif unverified_changed_packages:
            status = "preexisting_with_unverified_changes"
        else:
            status = "preexisting_only"

        payload["base"] = base_res
        payload["comparison"] = {
            "new_failures": new_failures,
            "preexisting_failures": preexisting_failures,
            "fixed_in_mr": fixed_in_mr,
            "new_failed_tests": new_failed_tests,
            "preexisting_failed_tests": preexisting_failed_tests,
            "masked_changed_packages": masked_entries,
            "unverified_changed_packages": unverified_changed_packages,
            "unattributed_failures": unattributed,
        }
        payload["status"] = status
        return payload
    finally:
        if not keep_dir and target_export_dir and target_export_dir.exists():
            shutil.rmtree(target_export_dir, ignore_errors=True)


TEST_SCOPE_LABELS = {
    "changed": "仅变更包，未覆盖依赖它们的其他包",
    "all": "全部包",
    "custom": "自定义命令",
}


def render_test_mr_text(payload: dict[str, Any]) -> str:
    target = payload.get("target") or {}
    lines = [
        f"## MR 测试摘要 · {payload.get('basename', '')}",
        "",
        f"- 仓库：`{payload.get('git_root', '')}`",
        f"- 目标 ref：`{target.get('ref', '')}` (`{target.get('commit', '')[:8]}`)",
        f"- 命令：`{target.get('command', '')}`",
        f"- 状态：{payload.get('status', '')} (exit={target.get('exit_code', '')})",
        f"- 范围：{TEST_SCOPE_LABELS.get(str(payload.get('scope')), '')}",
        f"- 完整日志：`{target.get('log_file', '')}`",
    ]
    reason = payload.get("inconclusive_reason") or target.get("inconclusive_reason")
    if reason:
        lines.append(f"- 未完成：{reason}")
    if target.get("env_failed_packages"):
        lines.append(f"- 因环境未运行的包：{', '.join(target['env_failed_packages'])}")
    if target.get("gomod_changed"):
        lines.append("- 提示：运行中 go.mod 被补全，MR 可能漏跑 `go mod tidy`")
    reused = target.get("reused_files") or []
    if reused:
        lines.append(f"- 复用本地文件：{', '.join(f'`{r}`' for r in reused)}")
    pkgs = target.get("packages") or []
    if pkgs:
        lines += ["", "### 包级结果", ""]
        for pkg in pkgs:
            detail = f" ({pkg['detail']})" if pkg.get("detail") else ""
            lines.append(f"- [{pkg['status']}] `{pkg['package']}`{detail}")
    comp = payload.get("comparison")
    if comp:
        lines += ["", "### 基线对照", ""]
        lines.append(f"- 新增失败包：{', '.join(comp.get('new_failures') or []) or '无'}")
        lines.append(f"- 预存失败包：{', '.join(comp.get('preexisting_failures') or []) or '无'}")
        if comp.get("unattributed_failures"):
            lines.append(f"- 无法归因的失败：{', '.join(comp['unattributed_failures'])}")
        if comp.get("new_failed_tests"):
            lines.append(f"- 新增失败用例：{', '.join(comp['new_failed_tests'])}")
        if comp.get("preexisting_failed_tests"):
            lines.append(f"- 预存失败用例：{', '.join(comp['preexisting_failed_tests'])}")
        base = payload.get("base") or {}
        if base.get("log_file"):
            lines.append(f"- 基线日志：`{base['log_file']}`")
        masked = comp.get("masked_changed_packages") or []
        if masked:
            lines += ["", "### 受预存失败遮蔽的变更包", ""]
            for item in masked:
                st = item.get("status", "")
                pkg_name = item.get("package", "")
                tests = ", ".join(item.get("targeted_tests") or [])
                if st == "passed":
                    lines.append(f"- [passed] `{pkg_name}` 定向补跑通过：{tests}")
                elif st == "failed":
                    tail = f"（{'; '.join(item.get('failure_summary') or [])}）" if item.get("failure_summary") else ""
                    lines.append(f"- [failed] `{pkg_name}` 定向补跑失败：{tests}{tail}")
                else:
                    lines.append(f"- [unverified] `{pkg_name}` 落入预存失败，且没有可用的定向补跑结果，未完成验证")
    summary = target.get("failure_summary") or []
    if summary:
        lines += ["", "### 失败摘要", ""]
        for item in summary:
            lines.append(f"- {item}")
    return "\n".join(lines).rstrip() + "\n"


def _load_json(path: str) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReviewError(f"failed to read JSON {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ReviewError(f"expected JSON object in {path}")
    return data


def emit(payload: dict[str, Any], code: int = 0) -> int:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="reviewctl")
    parser.add_argument("--root", default="", help="work workspace root")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_resolve = sub.add_parser("resolve-repo")
    p_resolve.add_argument("repo")
    p_resolve.add_argument("--project", default="")
    p_resolve.add_argument("--host", default="")
    p_resolve.add_argument("--mr-url", default="")

    p_inspect = sub.add_parser("inspect")
    p_inspect.add_argument("--repo", required=True)
    p_inspect.add_argument("--project", default="")
    p_inspect.add_argument("--host", default="")
    p_inspect.add_argument("--mr-url", default="")

    p_preview = sub.add_parser("preview")
    p_preview.add_argument("--repo", required=True)
    p_preview.add_argument("--mode", required=True, choices=["uncommitted", "default-branch", "commit", "range"])
    p_preview.add_argument("--commit", default="")
    p_preview.add_argument("--from", dest="from_ref", default="")
    p_preview.add_argument("--to", dest="to_ref", default="")
    p_preview.add_argument("--exclude", default="")
    p_preview.add_argument("--project", default="")
    p_preview.add_argument("--host", default="")
    p_preview.add_argument("--mr-url", default="")

    p_probe = sub.add_parser("probe")
    p_probe.add_argument("--engine", default="")
    p_probe.add_argument("--prefs", default="")

    p_prefs = sub.add_parser("prefs")
    prefs_sub = p_prefs.add_subparsers(dest="prefs_cmd", required=True)
    p_pg = prefs_sub.add_parser("get")
    p_pg.add_argument("--engine", default="")
    p_pg.add_argument("--prefs", default="")
    p_ps = prefs_sub.add_parser("set")
    p_ps.add_argument("--engine", default="")
    p_ps.add_argument("--model", default="")
    p_ps.add_argument("--provider", default="")
    p_ps.add_argument("--mode", default="")
    p_ps.add_argument("--default-engine", default="")
    p_ps.add_argument("--set-default-engine", action="store_true")
    p_ps.add_argument("--persist-default", default="")
    p_ps.add_argument("--deny", action="append", default=[], help="add a term that must not appear in comments")
    p_ps.add_argument("--undeny", action="append", default=[])
    p_ps.add_argument("--prefs", default="")
    p_pc = prefs_sub.add_parser("clear")
    p_pc.add_argument("--engine", default="")
    p_pc.add_argument("--prefs", default="")

    p_mr = sub.add_parser("parse-mr")
    p_mr.add_argument("--url", required=True)

    p_prep_mr = sub.add_parser("prepare-mr")
    p_prep_mr.add_argument("--url", required=True)
    p_prep_mr.add_argument("--repo", default="")
    p_prep_mr.add_argument("--exclude", default="")
    p_prep_mr.add_argument("--export-dir", default="")
    p_prep_mr.add_argument("--meta-out", default="")
    p_prep_mr.add_argument("--skip-fetch", action="store_true")
    p_prep_mr.add_argument("--prefs", default="")
    p_prep_mr.add_argument("--timeout", type=int, default=30)

    p_check = sub.add_parser("check-mr")
    p_check.add_argument("--meta-json", required=True)
    p_check.add_argument("--result-json", default="")
    p_check.add_argument("--repo", default="")
    p_check.add_argument("--mark-reviewed", default="", metavar="SHA")
    p_check.add_argument("--timeout", type=int, default=30)

    p_pub = sub.add_parser("publish")
    p_pub.add_argument("--result-json", required=True)
    p_pub.add_argument("--meta-json", required=True)
    p_pub.add_argument("--target", default="mr", choices=["mr", "commit", "inline"])
    p_pub.add_argument("--repo", default="")
    p_pub.add_argument("--allow-closed", action="store_true")
    p_pub.add_argument("--yes", action="store_true", help="post for real; default is a dry run")
    p_pub.add_argument("--prefs", default="")
    p_pub.add_argument("--timeout", type=int, default=30)

    p_name = sub.add_parser("change-name")
    p_name.add_argument("--repo-basename", required=True)
    p_name.add_argument("--mode", required=True)
    p_name.add_argument("--branch", default="")
    p_name.add_argument("--mr-iid", type=int, default=None)
    p_name.add_argument("--title", default="")
    p_name.add_argument("--commit", default="")

    p_render = sub.add_parser("render")
    p_render.add_argument("--result-json", "--ocr-json", dest="result_json", required=True)
    p_render.add_argument("--meta-json", required=True)
    p_render.add_argument("--format", default="summary", choices=["summary", "full", "comment"])
    p_render.add_argument("--output", default="")
    p_render.add_argument("--raw-markdown", action="store_true")
    p_render.add_argument("--prefs", default="")

    p_write = sub.add_parser("write")
    p_write.add_argument("--result-json", "--ocr-json", dest="result_json", required=True)
    p_write.add_argument("--meta-json", required=True)
    p_write.add_argument("--plan-md", default="")

    p_test_mr = sub.add_parser("test-mr")
    p_test_mr.add_argument("--repo", required=True)
    p_test_mr.add_argument("--ref", required=True)
    p_test_mr.add_argument("--base-ref", default="")
    p_test_mr.add_argument("--cmd", dest="test_cmd", default="")
    p_test_mr.add_argument("--timeout", type=int, default=300)
    p_test_mr.add_argument("--log-dir", default="")
    p_test_mr.add_argument("--keep-dir", action="store_true")
    p_test_mr.add_argument("--always-run-base", action="store_true")
    p_test_mr.add_argument("--scope", default="auto", choices=["auto", "all"],
                           help="auto: only changed Go packages when --base-ref is given")
    p_test_mr.add_argument("--allow-network", action="store_true",
                           help="use the caller's own GOPROXY/GOPRIVATE instead of local module caches only")
    p_test_mr.add_argument("--format", default="json", choices=["json", "text"])
    p_test_mr.add_argument("--project", default="")
    p_test_mr.add_argument("--host", default="")
    p_test_mr.add_argument("--mr-url", default="")

    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else repo_root_from_script()
    try:
        if args.cmd == "resolve-repo":
            payload = resolve_repo(
                root,
                args.repo,
                expected_project=args.project,
                expected_host=args.host,
                mr_url=args.mr_url,
            )
            if payload.get("ambiguous"):
                return emit({"ok": False, **payload}, 1)
            return emit({"ok": True, **payload})
        if args.cmd == "inspect":
            payload = inspect_repo(
                root,
                args.repo,
                expected_project=args.project,
                expected_host=args.host,
                mr_url=args.mr_url,
            )
            if payload.get("ambiguous"):
                return emit({"ok": False, **payload}, 1)
            return emit({"ok": True, **payload})
        if args.cmd == "preview":
            payload = preview_changes(
                root,
                args.repo,
                mode=args.mode,
                commit=args.commit,
                from_ref=args.from_ref,
                to_ref=args.to_ref,
                exclude=args.exclude,
                expected_project=args.project,
                expected_host=args.host,
                mr_url=args.mr_url,
            )
            if payload.get("ambiguous"):
                return emit({"ok": False, **payload}, 1)
            return emit({"ok": True, **payload})
        if args.cmd == "probe":
            return emit({"ok": True, **probe_engines(default_prefs_path(args.prefs), engine=args.engine)})
        if args.cmd == "prefs":
            ppath = default_prefs_path(args.prefs)
            if args.prefs_cmd == "get":
                data = load_prefs(ppath)
                if args.engine:
                    if args.engine not in ALLOWED_ENGINES:
                        raise ReviewError(f"unsupported engine: {args.engine}")
                    return emit({"ok": True, "prefs_path": str(ppath), "engine": args.engine, "data": data["engines"].get(args.engine, {})})
                return emit({"ok": True, "prefs_path": str(ppath), "data": data})
            if args.prefs_cmd == "set":
                updated = set_prefs(
                    ppath,
                    engine=args.engine,
                    model=args.model,
                    provider=args.provider,
                    mode=args.mode,
                    default_engine=args.default_engine,
                    set_default_engine=args.set_default_engine,
                    persist_default=args.persist_default,
                    deny=args.deny,
                    undeny=args.undeny,
                )
                return emit({"ok": True, "prefs_path": str(ppath), "data": updated})
            if args.prefs_cmd == "clear":
                updated = clear_prefs(ppath, engine=args.engine)
                return emit({"ok": True, "prefs_path": str(ppath), "data": updated})
        if args.cmd == "parse-mr":
            return emit({"ok": True, **parse_mr_url(args.url)})
        if args.cmd == "prepare-mr":
            payload = prepare_mr(
                root,
                args.url,
                repo=args.repo,
                exclude=args.exclude,
                export_dir=args.export_dir,
                meta_out=args.meta_out,
                skip_fetch=args.skip_fetch,
                prefs_path=default_prefs_path(args.prefs),
                timeout=args.timeout,
            )
            if payload.get("ambiguous"):
                return emit({"ok": False, **payload}, 1)
            return emit({"ok": True, **payload})
        if args.cmd == "check-mr":
            meta = _load_json(args.meta_json)
            review = _load_json(args.result_json) if args.result_json else None
            payload = check_mr(root, meta, result=review, repo=args.repo, timeout=args.timeout)
            if args.mark_reviewed:
                if args.mark_reviewed != payload["head_sha"]:
                    raise ReviewError(f"--mark-reviewed must equal the current head {payload['head_sha']}")
                meta["reviewed_sha"] = payload["head_sha"]
                meta["merge_base"] = payload["base_sha"] or meta.get("merge_base", "")
                if "new_notes" in payload:
                    meta["notes_count"] += payload["new_notes"]
                _save_json(Path(args.meta_json), meta)
                return emit({"ok": True, "marked_reviewed": args.mark_reviewed, "state": payload["state"]})
            fresh = payload["verdict"] == "fresh"
            return emit({"ok": fresh, **payload}, 0 if fresh else 1)
        if args.cmd == "publish":
            payload = publish_review(
                root,
                _load_json(args.result_json),
                _load_json(args.meta_json),
                target=args.target,
                confirmed=args.yes,
                allow_closed=args.allow_closed,
                denylist=load_prefs(default_prefs_path(args.prefs))["comment_denylist"],
                repo=args.repo,
                timeout=args.timeout,
            )
            ok = "blocked" not in payload and all(p["verified"] for p in payload.get("posted") or [])
            return emit({"ok": ok, **payload}, 0 if ok else 1)
        if args.cmd == "change-name":
            name = change_name(
                repo_basename=args.repo_basename,
                mode=args.mode,
                branch=args.branch,
                mr_iid=args.mr_iid,
                title=args.title,
                commit=args.commit,
            )
            return emit({"ok": True, "change_name": name})
        if args.cmd == "render":
            res = render_result(_load_json(args.result_json), _load_json(args.meta_json), fmt=args.format)
            if args.format == "comment":
                assert_comment_allowed(res["output"], load_prefs(default_prefs_path(args.prefs))["comment_denylist"])
            out_path: Path | None = None
            if args.output:
                out_path = Path(args.output).expanduser()
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(res["output"], encoding="utf-8")
            if args.raw_markdown:
                sys.stdout.write(res["output"])
                return 0
            extra = {"output_file": str(out_path)} if out_path is not None else {}
            return emit({"ok": True, **res, **extra})
        if args.cmd == "write":
            try:
                plan_text = Path(args.plan_md).read_text(encoding="utf-8") if args.plan_md else ""
            except OSError as exc:
                raise ReviewError(f"failed to read plan file {args.plan_md}: {exc}") from exc
            result = write_review(root, _load_json(args.result_json), _load_json(args.meta_json), plan_text=plan_text)
            return emit({"ok": True, **result})
        if args.cmd == "test-mr":
            payload = test_mr(
                root,
                args.repo,
                ref=args.ref,
                base_ref=args.base_ref,
                cmd=args.test_cmd,
                timeout=args.timeout,
                log_dir=args.log_dir,
                keep_dir=args.keep_dir,
                always_run_base=args.always_run_base,
                scope=args.scope,
                allow_network=args.allow_network,
                expected_project=args.project,
                expected_host=args.host,
                mr_url=args.mr_url,
            )
            if payload.get("ambiguous"):
                return emit({"ok": False, **payload}, 1)
            exit_code = {"pass": 0, "inconclusive": 2}.get(str(payload.get("status")), 1)
            if args.format == "text":
                sys.stdout.write(render_test_mr_text(payload))
                return exit_code
            return emit({"ok": exit_code == 0, **payload}, exit_code)
        raise ReviewError(f"unknown command: {args.cmd}")
    except ReviewError as exc:
        return emit({"ok": False, "error": str(exc)}, 1)


if __name__ == "__main__":
    raise SystemExit(main())
