#!/usr/bin/env python3
"""run_status.py <run-id|run-dir> [--json] —— acpx 委派运行的确定性状态判定。

状态指纹（依据 2026-09-24 实测，见 agent-roster 契约「受控执行」）：
- done        session/prompt 的 RESULT stopReason=end_turn 且最终文本非空（smoke 须精确回复 ok）
              （注意：请求 id 不是固定的 0/1/2——set_config_option（如 acpx 应用
              --model）会占用一个 id，prompt RESULT 实测落在 id=3。必须按
              session/prompt 事件的实际 id 匹配，不能硬编码）
- init-error  initialize 或 session/new 返回 JSON-RPC error（如未登录/认证失败），直接快失败
- failed      受派方明确报错（JSON-RPC error、适配器 systemError、结构化错误 JSON 或 smoke 输出非 ok）
- stuck       恰好停在 initialize/RESULT/session/new 三事件，无 RESULT(id=1)（会话建立无响应）
- cancelled   出现 session/cancel
- truncated   prompt 已发、有 update 流，但无 RESULT(id=2)（被截断的半成品）
- timed-out   status.json 记录的 timeout 已到期且未 done
- running     pid 存活（先等再判；体积多次复查不涨按 stuck/truncated 处置）
- not-started 无 run.ndjson

只做确定性判定，不解析自然语言意图。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

RUNS_ROOT = Path.home() / ".cache" / "agent-roster" / "runs"


def load_events(ndjson: Path) -> list[dict]:
    if not ndjson.exists():
        return []
    events: list[dict] = []
    for line in ndjson.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def result_for(events: list[dict], request_id: object) -> dict | None:
    """取该请求 id 的最后一个响应——中间可能有权限请求等同 id 响应（如 outcome:selected）。"""
    for event in reversed(events):
        if event.get("id") == request_id and ("result" in event or "error" in event):
            return event
    return None


def extract_final_text(events: list[dict]) -> str:
    """提取最终 assistant 文本，并去重同 messageId 在 usage_update 后的完整重放块。"""
    chunks: list[str] = []
    accumulated: dict[str, str] = {}
    seen_usage_after: set[str] = set()
    for event in events:
        update = (event.get("params") or {}).get("update") or {}
        kind = update.get("sessionUpdate")
        if kind == "usage_update":
            seen_usage_after.update(accumulated.keys())
            continue
        if kind != "agent_message_chunk":
            continue
        content = update.get("content") or {}
        if content.get("type") != "text":
            continue
        text = content.get("text", "")
        message_id = update.get("messageId")
        if isinstance(message_id, str) and message_id:
            prev = accumulated.get(message_id, "")
            if message_id in seen_usage_after and prev and text == prev:
                continue
            accumulated[message_id] = prev + text
        chunks.append(text)
    return "".join(chunks)


def final_text_length(events: list[dict]) -> int:
    return len(extract_final_text(events))


def parse_error_json_text(text: str) -> str | None:
    """识别适配器把 HTTP/API 错误 JSON 直接当成正文输出的情况。"""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    while lines and lines[0].startswith("Warning:"):
        lines.pop(0)
    candidate = "\n".join(lines).strip()
    if not (candidate.startswith("{") and candidate.endswith("}")):
        return None
    try:
        obj = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict) or obj.get("type") != "error":
        return None
    err = obj.get("error")
    if not isinstance(err, dict):
        return None
    code = err.get("code") or err.get("type") or obj.get("status")
    sub = err.get("subreason")
    msg = err.get("message") or ""
    parts = [str(p) for p in (code, sub) if p]
    prefix = " / ".join(parts)
    if prefix and msg:
        return f"{prefix}: {msg}"
    return msg or prefix or "structured error payload"


def has_system_error(events: list[dict]) -> bool:
    for event in events:
        update = (event.get("params") or {}).get("update") or {}
        meta = update.get("_meta")
        if not isinstance(meta, dict):
            continue
        for val in meta.values():
            if isinstance(val, dict):
                ts = val.get("threadStatus")
                if isinstance(ts, dict) and ts.get("type") == "systemError":
                    return True
    return False


def extract_failure(
    events: list[dict],
    final: dict | None,
    text: str,
    stop_reason: str | None,
    is_smoke: bool,
) -> str | None:
    if isinstance(final, dict) and isinstance(final.get("error"), dict):
        err = final["error"]
        data = err.get("data") if isinstance(err.get("data"), dict) else {}
        code = data.get("codexErrorInfo") or data.get("detailCode") or err.get("code")
        msg = data.get("message") or err.get("message") or ""
        if code and msg:
            return f"{code}: {msg}"
        return str(msg or code or "json-rpc error")

    json_err = parse_error_json_text(text)
    if has_system_error(events):
        return json_err or (text.strip()[:200] if text.strip() else "adapter reported systemError")
    if json_err is not None:
        return json_err

    if is_smoke and stop_reason == "end_turn":
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        normalized = re.sub(r"""[\s.!。`'"]+$""", "", cleaned).lstrip("""`'\"""").lower()
        if normalized != "ok":
            preview = cleaned.replace("\n", " ")[:120] or "(empty)"
            return f"smoke expected ok, got: {preview}"
    return None


def classify(run_dir: Path, now: float | None = None) -> dict:
    now = now if now is not None else time.time()
    ndjson = run_dir / "run.ndjson"
    status_path = run_dir / "status.json"
    pid_path = run_dir / "pid"

    status: dict = {}
    if status_path.exists():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            status = {}

    pid: int | None = None
    if pid_path.exists():
        try:
            pid = int(pid_path.read_text().strip())
        except ValueError:
            pid = None
    pid = status.get("pid", pid)

    pid_alive = False
    if isinstance(pid, int):
        try:
            os.kill(pid, 0)
            pid_alive = True
        except ProcessLookupError:
            pid_alive = False
        except PermissionError:
            pid_alive = True

    events = load_events(ndjson)
    size = ndjson.stat().st_size if ndjson.exists() else 0
    init_result = result_for(events, 0)
    session_result = result_for(events, 1)
    init_error: str | None = None
    for res in (init_result, session_result):
        if res and isinstance(res.get("error"), dict):
            err_obj = res["error"]
            parts = [str(err_obj.get("message") or "").strip()]
            if err_obj.get("code") is not None:
                parts.insert(0, f"code={err_obj['code']}")
            if err_obj.get("data"):
                parts.append(f"({err_obj['data']})")
            init_error = " ".join(p for p in parts if p) or "JSON-RPC error"
            break
    prompt_id = None
    for event in events:
        if event.get("method") == "session/prompt":
            prompt_id = event.get("id")
    prompt_sent = prompt_id is not None
    final = result_for(events, prompt_id) if prompt_sent else None
    if final is None:
        # 兜底：任何带 stopReason 的 RESULT 都视为 prompt 的响应
        for event in reversed(events):
            if "stopReason" in (event.get("result") or {}):
                final = event
                break
    stop_reason = (final or {}).get("result", {}).get("stopReason") if final else None
    text = extract_final_text(events)
    text_length = len(text)
    failure_reason = extract_failure(
        events, final, text, stop_reason, bool(status.get("smoke"))
    )
    cancelled = any(
        event.get("method") == "session/cancel"
        or ((event.get("params") or {}).get("update") or {}).get("sessionUpdate") == "session_cancelled"
        for event in events
    )

    started = status.get("started_at")
    timeout_seconds = status.get("timeout_seconds")
    timed_out = False
    if isinstance(started, (int, float)) and isinstance(timeout_seconds, (int, float)):
        timed_out = now > started + timeout_seconds

    if not events:
        state = "not-started"
    elif failure_reason is not None:
        state = "failed"
    elif stop_reason == "end_turn" and text_length > 0:
        state = "done"
    elif init_error is not None:
        state = "init-error"
    elif timed_out:
        state = "timed-out"
    elif cancelled:
        state = "cancelled"
    elif init_result is not None and len(events) <= 3 and session_result is None:
        state = "stuck"
    elif pid_alive:
        state = "running"
    elif prompt_sent and final is None:
        state = "truncated"
    elif session_result is None:
        state = "stuck"
    else:
        state = "truncated" if prompt_sent else "unknown"

    actions = {
        "not-started": "委派尚未产生事件流：确认命令是否真的启动（stderr 与退出码）。",
        "done": "回收产出；核对最终文本体量与任务是否相称。",
        "failed": "受派方报错（认证、模型不可用、配额耗尽或冒烟输出不符）：按「受派方没起来」处置——先核对 error 原因再换候选或等恢复。",
        "timed-out": "按 timeout 处置：已产生部分产出可作输入缩小范围重发一次，否则换人。",
        "cancelled": "被终止（timeout 或手动）。确认截断点后决定重发或换人。",
        "init-error": "初始化或会话建立返回 JSON-RPC error（如未登录/认证失效）：按「受派方没起来」处置——不要重试同一 Endpoint，先探测修复登录态或换候选。",
        "stuck": "会话建立无响应：按「受派方没起来」处置——不要重试同一 Endpoint，先探测再换候选。",
        "running": "仍在运行：等下一轮复查；若体积连续复查不涨且 pid 仍在，按 stuck 处置。",
        "truncated": "半成品：不算完成。缩小范围重发一次（同一 Endpoint 仅一次），仍失败换人。",
        "unknown": "无法判定：人工检查 run 目录。",
    }
    return {
        "run_dir": str(run_dir),
        "state": state,
        "action": actions[state],
        "error": failure_reason or init_error,
        "pid": pid,
        "pid_alive": pid_alive,
        "events": len(events),
        "ndjson_bytes": size,
        "final_text_length": text_length,
        "stop_reason": stop_reason,
        "timed_out": timed_out,
        "endpoint": status.get("endpoint"),
        "model": status.get("model"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="acpx 委派运行状态判定（确定性指纹）")
    parser.add_argument("target", help="run-id 或 run 目录路径")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = parser.parse_args(argv)

    target = Path(args.target)
    run_dir = target if target.is_dir() else RUNS_ROOT / args.target
    if not run_dir.is_dir():
        print(f"error: run 目录不存在: {run_dir}", file=sys.stderr)
        return 2

    report = classify(run_dir)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"state: {report['state']}")
        print(f"action: {report['action']}")
        if report.get("error"):
            print(f"error: {report['error']}")
        print(f"events: {report['events']}  ndjson: {report['ndjson_bytes']}B  final_text: {report['final_text_length']}B")
        if report["stop_reason"]:
            print(f"stop_reason: {report['stop_reason']}")
        print(f"pid: {report['pid']} (alive={report['pid_alive']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
