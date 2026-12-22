#!/usr/bin/env python3
"""
Compile a flow-spec.json into a standalone interactive Flow Atlas HTML file.

Usage:
  python3 render_flow.py <spec.json> <output.html> [--plain] [--auto-layout] [--force-layout]
"""
from __future__ import annotations

import argparse
import base64
import copy
import gzip
import html
import json
import math
import re
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _geom import (  # noqa: E402
    auto_edge_points,
    best_label_pos,
    compute_service_box,
    est_text_width,
    has_lane_detail,
    lane_badge_rect,
    service_badge_layout,
    spine_capsule_rect,
)

DEFAULT_CAT_CONFIG = {
    "entity":    {"label": "实体", "bg": "#dbeafe", "fg": "#1d4ed8"},
    "config":    {"label": "配置", "bg": "#fef3c7", "fg": "#b45309"},
    "id":        {"label": "ID",   "bg": "#e0e7ff", "fg": "#3730a3"},
    "enum":      {"label": "枚举", "bg": "#ccfbf1", "fg": "#0f766e"},
    "transform": {"label": "转换", "bg": "#ffedd5", "fg": "#c2410c"},
}

KIND_STYLE = {
    "entity":  {"fill": "#ffffff", "stroke": "#3b82f6", "fg": "#1e3a8a", "subBg": "#eff6ff", "subBd": "#bfdbfe", "subFg": "#1d4ed8"},
    "config":  {"fill": "#fffbeb", "stroke": "#d97706", "fg": "#92400e", "subBg": "#ffffff", "subBd": "#fde68a", "subFg": "#b45309"},
    "process": {"fill": "#f0fdfa", "stroke": "#0f766e", "fg": "#115e59", "subBg": "#ffffff", "subBd": "#99f6e4", "subFg": "#0f766e"},
    "hub":     {"fill": "#ffffff", "stroke": "#0891b2", "fg": "#155e75", "subBg": "#ecfeff", "subBd": "#a5f3fc", "subFg": "#0891b2"},
}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def _parse_hex_rgb(color: str | None) -> tuple[int, int, int] | None:
    if not color or not isinstance(color, str):
        return None
    s = color.strip()
    if not s.startswith("#"):
        return None
    hx = s[1:]
    if len(hx) == 3 and all(c in "0123456789abcdefABCDEF" for c in hx):
        return (int(hx[0] * 2, 16), int(hx[1] * 2, 16), int(hx[2] * 2, 16))
    if len(hx) == 6 and all(c in "0123456789abcdefABCDEF" for c in hx):
        return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))
    return None


def _rel_luminance(rgb: tuple[int, int, int]) -> float:
    def _chan(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _chan(r) + 0.7152 * _chan(g) + 0.0722 * _chan(b)


def _contrast_ratio(c1: str | None, c2: str | None) -> float | None:
    rgb1 = _parse_hex_rgb(c1)
    rgb2 = _parse_hex_rgb(c2)
    if rgb1 is None or rgb2 is None:
        return None
    l1 = _rel_luminance(rgb1)
    l2 = _rel_luminance(rgb2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _pick_readable_fg(
    bg: str,
    candidates: list[str | None],
    fallback: str = "#1e293b",
    min_ratio: float = 3.0,
) -> str:
    bg_rgb = _parse_hex_rgb(bg)
    for cand in candidates:
        if not cand or not isinstance(cand, str) or not cand.strip():
            continue
        if bg_rgb is None:
            return cand
        ratio = _contrast_ratio(cand, bg)
        if ratio is None or ratio >= min_ratio:
            return cand
    return fallback


def pretty_json_code(code_str):
    """Auto beauty-format valid JSON code blocks so they never render as a single minified line."""
    if not code_str or not isinstance(code_str, str):
        return code_str
    s = code_str.strip()
    if s.startswith("{") or s.startswith("["):
        try:
            return json.dumps(json.loads(s), ensure_ascii=False, indent=2)
        except Exception:
            return code_str
    return code_str


def rounded_polyline_path(pts, radius=14):
    """Convert a list of [x, y] points into an SVG path with quadratic-Bezier rounded corners."""
    if len(pts) < 2:
        return ""
    if len(pts) == 2:
        return f"M {pts[0][0]:.1f} {pts[0][1]:.1f} L {pts[1][0]:.1f} {pts[1][1]:.1f}"

    segs = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        v1x, v1y = p0[0] - p1[0], p0[1] - p1[1]
        v2x, v2y = p2[0] - p1[0], p2[1] - p1[1]
        d1 = math.hypot(v1x, v1y)
        d2 = math.hypot(v2x, v2y)
        if d1 == 0 or d2 == 0:
            segs.append(f"L {p1[0]:.1f} {p1[1]:.1f}")
            continue
        r = min(radius, d1 / 2.2, d2 / 2.2)
        ax, ay = p1[0] + v1x / d1 * r, p1[1] + v1y / d1 * r
        bx, by = p1[0] + v2x / d2 * r, p1[1] + v2y / d2 * r
        segs.append(f"L {ax:.1f} {ay:.1f} Q {p1[0]:.1f} {p1[1]:.1f} {bx:.1f} {by:.1f}")
    segs.append(f"L {pts[-1][0]:.1f} {pts[-1][1]:.1f}")
    return " ".join(segs)


def render_inline_md(text):
    """Escape HTML and support lightweight inline `code`, **bold**, and newlines."""
    s = esc(text)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s.replace("\n", "<br>")


def render_foldable_config_html(item, configs_map):
    """Render a zero-duplication <details class='cfg-fold'> inside Logic Explainer demos."""
    ref = item.get("configRef")
    if ref and ref in configs_map:
        entry = configs_map[ref]
        raw = str(entry.get("content", ""))
        title = item.get("title") or entry.get("title") or ref
        source = entry.get("source", "")
        note = entry.get("note", "")
        verified = entry.get("verifiedAt", "")
        lines = raw.count("\n") + 1 if raw else 0
        b = len(raw.encode("utf-8"))
        btxt = f"{b / 1024:.1f} KB" if b >= 1024 else f"{b} B"
        open_attr = " open" if item.get("open") else ""
        meta_parts = []
        if source:
            meta_parts.append(f"<span><strong>来源：</strong><code>{esc(source)}</code></span>")
        if note:
            meta_parts.append(f"<span><strong>说明：</strong>{esc(note)}</span>")
        meta_html = f'<div class="cfg-meta-bar">{" · ".join(meta_parts)}</div>' if meta_parts else ""
        vbadge = f'<span class="cfg-sum-verified">核实 {esc(verified)}</span>' if verified else ""
        return (
            f'<details class="cfg-fold" data-cfg-ref="{esc(ref)}" data-cfg-cache="store:{esc(ref)}" '
            f'ontoggle="hydrateCfgFold(this)"{open_attr}>'
            f'<summary>'
            f'<span class="cfg-sum-left">'
            f'<span class="cfg-sum-title">{esc(title)}</span>'
            f'<span class="cfg-sum-meta">{lines} 行 · {btxt}</span>'
            f'{vbadge}</span>'
            f'<span class="cfg-sum-right">'
            f'<button type="button" class="cfg-copy-btn" onclick="copyCfgFold(event,\'store:{esc(ref)}\',this)">复制</button>'
            f'<span class="cfg-toggle-hint"></span></span>'
            f'</summary>'
            f'{meta_html}'
            f'<div class="cfg-tools" style="display:none"></div>'
            f'<div class="cfg-tree-wrap" style="display:none"></div>'
            f'<pre class="cfg-body-pre" data-hydrated="0"></pre>'
            f'</details>'
        )
    raw = pretty_json_code(str(item.get("content", "")))
    title = item.get("title") or "完整配置"
    source = item.get("source", "")
    lines = raw.count("\n") + 1 if raw else 0
    b = len(raw.encode("utf-8"))
    btxt = f"{b / 1024:.1f} KB" if b >= 1024 else f"{b} B"
    open_attr = " open" if item.get("open") else ""
    meta_html = f'<div class="cfg-meta-bar"><span><strong>来源：</strong><code>{esc(source)}</code></span></div>' if source else ""
    return (
        f'<details class="cfg-fold"{open_attr}>'
        f'<summary>'
        f'<span class="cfg-sum-left">'
        f'<span class="cfg-sum-title">{esc(title)}</span>'
        f'<span class="cfg-sum-meta">{lines} 行 · {btxt}</span></span>'
        f'<span class="cfg-sum-right"><span class="cfg-toggle-hint"></span></span>'
        f'</summary>'
        f'{meta_html}'
        f'<pre class="cfg-body-pre" data-hydrated="1">{esc(raw)}</pre>'
        f'</details>'
    )


def render_logic_explainers(explainers, configs_map=None):
    """Render top-right toolbar button + multi-tab Core Logic Explainer modal."""
    if not explainers:
        return "", ""
    configs_map = configs_map or {}

    n_tabs = len(explainers)
    btn_html = (
        f'<button class="btn-logic" id="btn-open-logic" '
        f'title="用白话与实操例题拆解画布背后的 {n_tabs} 大核心机制">核心逻辑解读 ✦</button>'
    )
    tabs_html = []
    panels_html = []
    for idx, exp in enumerate(explainers):
        tid = esc(exp.get("id", f"tab-{idx+1}"))
        active = " active" if idx == 0 else ""
        tabs_html.append(
            f'<button class="ltab{active}" data-ltab="{tid}">{esc(exp.get("tab", tid))}</button>'
        )
        parts = []
        if exp.get("tldr"):
            parts.append(f'<div class="l-tldr">{render_inline_md(exp["tldr"])}</div>')

        steps = exp.get("steps") or []
        if steps:
            col_cls = " cols-2" if len(steps) == 2 else (" cols-3" if len(steps) == 3 else "")
            step_cards = []
            for s in steps:
                hi = " hi" if s.get("highlight") else ""
                code_foot = f'<div class="l-step-code">{esc(s["code"])}</div>' if s.get("code") else ""
                step_cards.append(
                    f'<div class="l-step{hi}">'
                    f'<div class="l-step-top"><span class="l-badge">{esc(s.get("badge", "•"))}</span>'
                    f'<div class="l-step-t">{esc(s.get("title", ""))}</div></div>'
                    f'<div class="l-step-b">{render_inline_md(s.get("body", ""))}</div>'
                    f'{code_foot}</div>'
                )
            parts.append(f'<div class="l-steps{col_cls}">{"".join(step_cards)}</div>')

        for demo in exp.get("demos") or []:
            dparts = []
            pill = ""
            if demo.get("pill"):
                ptone = esc(demo.get("pillTone", "blue"))
                pill = f' <span class="l-pill {ptone}">{esc(demo["pill"])}</span>'
            dparts.append(f'<div class="l-demo-h">{render_inline_md(demo.get("title", ""))}{pill}</div>')

            tbl = demo.get("table")
            if tbl and tbl.get("headers"):
                ths = "".join(f"<th>{render_inline_md(h)}</th>" for h in tbl["headers"])
                trs = []
                for row in tbl.get("rows") or []:
                    tds = "".join(f"<td>{render_inline_md(cell)}</td>" for cell in row)
                    trs.append(f"<tr>{tds}</tr>")
                dparts.append(
                    f'<div class="l-table-wrap"><table class="l-table"><thead><tr>{ths}</tr></thead>'
                    f'<tbody>{"".join(trs)}</tbody></table></div>'
                )

            boxes = demo.get("boxes") or []
            if boxes:
                bcol = " cols-1" if len(boxes) == 1 else (" cols-2" if len(boxes) == 2 else "")
                bcards = []
                for b in boxes:
                    tone = esc(b.get("tone", ""))
                    tone_cls = f" {tone}" if tone else ""
                    chips_html = ""
                    if b.get("chips"):
                        ch = "".join(
                            f'<span class="l-chip {esc(c.get("state", ""))}">{esc(c.get("text", ""))}</span>'
                            for c in b["chips"]
                        )
                        chips_html = f'<div class="l-chip-row">{ch}</div>'
                    bcode = f'<pre class="l-code">{esc(b["code"])}</pre>' if b.get("code") else ""
                    bcards.append(
                        f'<div class="l-box{tone_cls}">'
                        f'<div class="l-box-h">{render_inline_md(b.get("title", ""))}</div>'
                        f'<div>{render_inline_md(b.get("body", ""))}</div>'
                        f'{chips_html}{bcode}</div>'
                    )
                dparts.append(f'<div class="l-board{bcol}">{"".join(bcards)}</div>')

            if demo.get("code"):
                dparts.append(f'<pre class="l-code">{esc(demo["code"])}</pre>')
            for fcfg in demo.get("foldableConfigs") or []:
                dparts.append(render_foldable_config_html(fcfg, configs_map))
            parts.append(f'<div class="l-demo">{"".join(dparts)}</div>')

        myths = exp.get("myths") or []
        if myths:
            mcards = []
            for m in myths:
                mcards.append(
                    f'<div class="l-myth">'
                    f'<div class="l-myth-no">❌ {render_inline_md(m.get("no", ""))}</div>'
                    f'<div class="l-myth-yes">✅ {render_inline_md(m.get("yes", ""))}</div>'
                    f'<div>{render_inline_md(m.get("detail", ""))}</div>'
                    f'</div>'
                )
            parts.append(f'<div class="l-myths">{"".join(mcards)}</div>')

        jumps = exp.get("jumps") or []
        if jumps:
            jbtns = []
            for j in jumps:
                jtype = j.get("type", "node")
                jid = esc(j.get("id", ""))
                jlabel = esc(j.get("label", jid))
                if jtype == "concept":
                    fn = f"jumpConceptFromLogic('{jid}')"
                elif jtype == "tab":
                    fn = f"openLogicModal('{jid}')"
                else:
                    fn = f"jumpNodeFromLogic('{jid}')"
                jbtns.append(f'<button class="l-jump-btn" onclick="{fn}">{jlabel}</button>')
            parts.append(f'<div class="l-jumps"><span>直达画布与概念卡：</span>{"".join(jbtns)}</div>')

        panels_html.append(f'<div class="lpanel{active}" data-lpanel="{tid}">{"".join(parts)}</div>')

    modal_html = (
        '<div class="logic-backdrop" id="logic-backdrop" aria-hidden="true">'
        '<div class="logic-modal" role="dialog" aria-modal="true" aria-label="核心逻辑白话解读">'
        '<div class="logic-head">'
        '<div class="logic-head-top">'
        '<div>'
        f'<div class="logic-kicker">DEEP LOGIC EXPLAINER · {n_tabs} 个核心机制速览</div>'
        '<h2 class="logic-title">核心逻辑解读</h2>'
        '</div>'
        '<button class="btn-close" id="btn-close-logic" title="关闭 (Esc)">✕</button>'
        '</div>'
        f'<div class="logic-tabs" id="logic-tabs">{"".join(tabs_html)}</div>'
        '</div>'
        f'<div class="logic-body">{"".join(panels_html)}</div>'
        '</div></div>'
    )
    return btn_html, modal_html


def render_spec(spec: dict, out_path: Path, plain: bool = False, quiet: bool = False) -> dict:
    spec = copy.deepcopy(spec)
    meta = spec["meta"]
    lanes = spec.get("lanes", [])
    nodes_list = spec.get("nodes", [])
    edges_list = spec.get("edges", [])
    services_list = spec.get("services", [])
    concepts_list = spec.get("concepts", [])
    cat_config = spec.get("categories", DEFAULT_CAT_CONFIG)

    logic_explainers = spec.get("logicExplainers", [])
    configs_map = spec.get("configs", {}) or {}

    # Auto beauty-format JSON inside configs{} store
    for cfg_key, cfg_val in configs_map.items():
        if isinstance(cfg_val, dict) and cfg_val.get("content") is not None:
            fmt = str(cfg_val.get("format", "")).lower()
            if fmt in ("", "json"):
                cfg_val["content"] = pretty_json_code(str(cfg_val["content"]))

    # Auto beauty-format all JSON code blocks (including step-level samples)
    for group in (lanes, nodes_list, edges_list, concepts_list):
        for obj in group:
            if obj.get("code"):
                obj["code"] = pretty_json_code(obj["code"])
            for step in obj.get("flow") or []:
                if isinstance(step, dict) and isinstance(step.get("sample"), dict):
                    for blk in step["sample"].get("blocks") or []:
                        if blk.get("code"):
                            blk["code"] = pretty_json_code(blk["code"])

    nodes_by_id = {n["id"]: n for n in nodes_list}

    # Canvas dimensions
    width = meta.get("width") or (max((l["x"] + l["w"] for l in lanes), default=1600) + 24)
    height = meta.get("height") or (max((l["y"] + l["h"] for l in lanes), default=720) + 24)
    meta["width"] = width
    meta["height"] = height

    svg_parts = [
        f'<svg id="flow-svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'font-family="-apple-system,BlinkMacSystemFont,\'PingFang SC\',\'Microsoft YaHei\',sans-serif">',
        '  <defs>',
        '    <marker id="arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#64748b"/></marker>',
        '    <marker id="arr-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#0891b2"/></marker>',
        '    <marker id="arr-orange" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#ea580c"/></marker>',
        '    <g id="ico-nq" fill="none" stroke="#4338ca" stroke-width="1.55" stroke-linecap="round">'
        '<line x1="-5" y1="-3.6" x2="5" y2="-3.6"/><circle cx="-1.5" cy="-3.6" r="1.5" fill="#eef2ff" stroke-width="1.35"/>'
        '<line x1="-5" y1="0" x2="5" y2="0"/><circle cx="2" cy="0" r="1.5" fill="#eef2ff" stroke-width="1.35"/>'
        '<circle cx="-4" cy="3.6" r="1.15" fill="#4338ca" stroke="none"/><line x1="-1.2" y1="3.6" x2="5" y2="3.6"/>'
        '</g>',
        '  </defs>',
    ]

    # 0. Optional top stage spine bar (click to focus lane)
    spine_list = spec.get("spine", []) or []
    lanes_by_id = {l["id"]: l for l in lanes}
    if spine_list:
        for idx, sp in enumerate(spine_list):
            lane_ref = lanes_by_id.get(sp.get("lane", ""))
            sx, sy, sw, sh = spine_capsule_rect(sp, idx, lanes_by_id)
            sbg = sp.get("bg", lane_ref.get("bg", "#f8fafc") if lane_ref else "#f8fafc")
            sbd = sp.get("border", lane_ref.get("border", "#cbd5e1") if lane_ref else "#cbd5e1")
            if sp.get("fg"):
                sfg = sp["fg"]
            elif lane_ref:
                sfg = _pick_readable_fg(
                    sbg,
                    [lane_ref.get("badgeFg"), lane_ref.get("badgeBg"), lane_ref.get("border"), "#1d4ed8"],
                    fallback="#1e293b",
                    min_ratio=3.0,
                )
            else:
                sfg = "#1d4ed8"
            lid = esc(sp.get("lane", ""))
            sp_title = sp.get("title") or sp.get("label", "")
            sp_sub = sp.get("sub", "")
            if sp_sub:
                sp_text = (
                    f'<text x="{sx + 14}" y="{sy + 20}" font-size="12" font-weight="800" fill="{sfg}">{esc(sp_title)}</text>'
                    f'<text x="{sx + 14}" y="{sy + 37}" font-size="10.5" font-weight="500" fill="#475569">{esc(sp_sub)}</text>'
                )
            else:
                sp_text = f'<text x="{sx + sw / 2:.1f}" y="{sy + sh / 2 + 4.5:.1f}" font-size="12" font-weight="800" fill="{sfg}" text-anchor="middle">{esc(sp_title)}</text>'
            sp_detail_btn = ""
            if lane_ref and has_lane_detail(lane_ref) and sw >= 200:
                dbw, dbh = 66, 22
                dbx = sx + sw - dbw - 10
                dby = sy + (sh - dbh) / 2
                sp_detail_btn = (
                    f'<g class="spine-detail-btn" data-open-lane="{lid}">'
                    f'<title>查看该阶段完整详情（输入 / 输出 / 步骤）</title>'
                    f'<rect x="{dbx:.1f}" y="{dby:.1f}" width="{dbw}" height="{dbh}" rx="7" fill="rgba(255,255,255,0.86)" stroke="{sbd}" stroke-width="1.1"/>'
                    f'<text x="{dbx + dbw / 2:.1f}" y="{dby + 14.5:.1f}" font-size="10.5" font-weight="700" fill="{sfg}" text-anchor="middle">详情 ↗</text>'
                    f'</g>'
                )
            svg_parts.append(
                f'  <g class="spine-pill" data-focus-lane="{lid}">'
                f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="12" fill="{sbg}" stroke="{sbd}" stroke-width="1.4"/>'
                f'{sp_text}{sp_detail_btn}'
                f'</g>'
            )
            if idx < len(spine_list) - 1:
                nxt = spine_list[idx + 1]
                nlane = lanes_by_id.get(nxt.get("lane", ""))
                nx = nxt.get("x", nlane["x"] if nlane else sx + sw + 24)
                ay = sy + sh / 2
                if nx > sx + sw + 4:
                    svg_parts.append(
                        f'  <line x1="{sx + sw + 3}" y1="{ay:.1f}" x2="{nx - 4}" y2="{ay:.1f}" stroke="#94a3b8" stroke-width="1.8" marker-end="url(#arr)"/>'
                    )

    # 1. Lanes
    for l in lanes:
        lid = esc(l["id"])
        bg = l.get("bg", "#f8fafc")
        bd = l.get("border", "#cbd5e1")
        bbg = l.get("badgeBg", "#dbeafe")
        bfg = l.get("badgeFg", "#1d4ed8")
        bx, by, bw, bh = lane_badge_rect(l)
        detailed = has_lane_detail(l)
        svg_parts.append(
            f'  <rect class="lane-box" data-lane-id="{lid}" x="{l["x"]}" y="{l["y"]}" width="{l["w"]}" height="{l["h"]}" rx="22" fill="{bg}" stroke="{bd}" stroke-width="1.5"/>'
        )
        if detailed:
            cx = bx + bw - 13.0
            cy = by + bh / 2.0
            tx = bx + (bw - 20.0) / 2.0
            svg_parts.append(
                f'  <g class="lane-badge" data-lane-id="{lid}">'
                f'<title>点击查看「{esc(l["label"])}」阶段详情卡片（输入 / 输出 / 步骤）</title>'
                f'<rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" rx="13" fill="{bbg}" stroke="{bd}" stroke-width="1"/>'
                f'<text x="{tx:.1f}" y="{by + 17}" font-size="12" font-weight="700" fill="{bfg}" text-anchor="middle">{esc(l["label"])}</text>'
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="rgba(255,255,255,0.85)" stroke="{bfg}" stroke-width="1.1"/>'
                f'<text x="{cx:.1f}" y="{cy + 3.5:.1f}" font-size="9.5" font-weight="800" fill="{bfg}" text-anchor="middle">i</text>'
                f'</g>'
            )
        else:
            svg_parts.append(
                f'  <g class="lane-badge" data-lane-id="{lid}">'
                f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="13" fill="{bbg}"/>'
                f'<text x="{bx + bw / 2:.1f}" y="{by + 17}" font-size="12" font-weight="700" fill="{bfg}" text-anchor="middle">{esc(l["label"])}</text>'
                f'</g>'
            )

    # 2. Service / Module dashed boundaries
    services_map = {}
    if services_list:
        svg_parts.append('  <g id="service-boundaries">')
        for s in services_list:
            sx, sy, sw, sh = compute_service_box(s, nodes_by_id)
            stroke = s.get("stroke", "#3b82f6")
            fill = s.get("fill", "rgba(59,130,246,0.04)")
            bbg = s.get("badgeBg", "#dbeafe")
            bfg = s.get("badgeFg", "#1d4ed8")
            (bx, by, bw, bh), svc_font = service_badge_layout(s, (sx, sy, sw, sh))
            svg_parts.append(
                f'    <g class="svc-group" data-svc-id="{esc(s["id"])}">'
                f'<rect class="svc-box" x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="16" fill="{fill}" stroke="{stroke}" stroke-width="1.5" stroke-dasharray="7 5"/>'
                f'<g class="svc-badge" data-svc-id="{esc(s["id"])}">'
                f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{bbg}" stroke="{stroke}" stroke-width="1"/>'
                f'<text x="{bx + bw / 2:.1f}" y="{by + 14}" font-size="{svc_font}" font-weight="700" fill="{bfg}" text-anchor="middle">{esc(s["name"])}</text>'
                f'</g></g>'
            )
            services_map[s["id"]] = s
        svg_parts.append('  </g>')

    # Determine mainline nodes (explicit mainline=true, else auto non-config top-level nodes)
    has_explicit_mainline = any("mainline" in n for n in nodes_list)
    mainline_node_ids = set()
    for n in nodes_list:
        if has_explicit_mainline:
            if n.get("mainline"):
                mainline_node_ids.add(n["id"])
        else:
            if n.get("kind") != "config":
                mainline_node_ids.add(n["id"])

    # 3. Edges (rounded Bezier + 16px hit target + clickable label)
    edges_map = {}
    edge_labels_svg = []
    for e in edges_list:
        pts = e.get("points")
        if not pts:
            pts = auto_edge_points(nodes_by_id[e["from"]], nodes_by_id[e["to"]])
        d_path = rounded_polyline_path(pts, radius=e.get("radius", 14))
        color = e.get("color", "#64748b")
        marker = "url(#arr-orange)" if color == "#ea580c" else ("url(#arr-teal)" if color == "#0891b2" else "url(#arr)")
        dash = ' stroke-dasharray="5 4"' if e.get("dashed") else ""
        is_ml_edge = e.get("mainline") if "mainline" in e else (e["from"] in mainline_node_ids and e["to"] in mainline_node_ids and not e.get("dashed"))
        ml_edge_cls = " is-mainline" if is_ml_edge else ""
        svg_parts.append(
            f'  <g class="edge-group{ml_edge_cls}" data-edge-id="{esc(e["id"])}">'
            f'<path class="edge-hit" d="{d_path}" fill="none" stroke="transparent" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path class="edge-line" d="{d_path}" fill="none" stroke="{color}" stroke-width="1.6"{dash} stroke-linecap="round" stroke-linejoin="round" marker-end="{marker}"/>'
            f'</g>'
        )
        if e.get("label"):
            lx, ly = e.get("labelPos") or best_label_pos(pts)
            lw = max(56, int(est_text_width(e["label"], 10.5) + 18))
            edge_labels_svg.append(
                f'  <g class="edge-label-btn{ml_edge_cls}" data-edge-id="{esc(e["id"])}">'
                f'<rect x="{lx - lw / 2:.1f}" y="{ly - 10:.1f}" width="{lw}" height="20" rx="6" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
                f'<text x="{lx:.1f}" y="{ly + 4:.1f}" font-size="10.5" font-weight="600" fill="{color}" text-anchor="middle">{esc(e["label"])}</text>'
                f'</g>'
            )
        e_entry = dict(e)
        e_entry.setdefault("fromLabel", nodes_by_id[e["from"]]["entity"] if e["from"] in nodes_by_id else e["from"])
        e_entry.setdefault("toLabel", nodes_by_id[e["to"]]["entity"] if e["to"] in nodes_by_id else e["to"])
        edges_map[e["id"]] = e_entry

    # 4. Nodes (containers first, leaf nodes on top)
    ordered_nodes = sorted(nodes_list, key=lambda n: 0 if n.get("container") else 1)
    for n in ordered_nodes:
        is_ms = bool(n.get("milestone"))
        if is_ms:
            st = {"fill": "#fff7ed", "stroke": "#ea580c", "fg": "#9a3412", "subBg": "#ffedd5", "subBd": "#fdba74", "subFg": "#c2410c"}
        else:
            st = KIND_STYLE.get(n.get("kind", "entity"), KIND_STYLE["entity"])
        fill = n.get("fill", st["fill"])
        stroke = n.get("stroke", st["stroke"])
        fg = n.get("fg", st["fg"])
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        rx = 14 if n.get("container") or n.get("kind") == "hub" or is_ms else 11
        sw = 2.2 if is_ms else (2 if n.get("kind") == "hub" else 1.6)
        cls_parts = ["node"]
        if is_ms:
            cls_parts.append("milestone")
        if n["id"] in mainline_node_ids:
            cls_parts.append("is-mainline")
        cls = " ".join(cls_parts)
        if n.get("container"):
            sub_txt = f'<text x="{x + w / 2:.1f}" y="{y + 38}" font-size="9.8" font-weight="600" fill="{st["subFg"]}" text-anchor="middle">{esc(n["subtitle"])}</text>' if n.get("subtitle") else ""
            svg_parts.append(
                f'  <g class="{cls}" data-id="{esc(n["id"])}">'
                f'<rect class="box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
                f'<text x="{x + w / 2:.1f}" y="{y + 22}" font-size="12.5" font-weight="700" fill="{fg}" text-anchor="middle">{esc(n["entity"])}</text>'
                f'{sub_txt}'
                f'</g>'
            )
        elif n.get("subtitle"):
            sub_w = min(w - 14, max(76, int(est_text_width(n["subtitle"], 10) + 18)))
            svg_parts.append(
                f'  <g class="{cls}" data-id="{esc(n["id"])}">'
                f'<rect class="box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
                f'<text x="{x + w / 2:.1f}" y="{y + h * 0.40:.1f}" font-size="12" font-weight="700" fill="{fg}" text-anchor="middle">{esc(n["entity"])}</text>'
                f'<rect x="{x + (w - sub_w) / 2:.1f}" y="{y + h * 0.54:.1f}" width="{sub_w}" height="19" rx="6" fill="{st["subBg"]}" stroke="{st["subBd"]}"/>'
                f'<text x="{x + w / 2:.1f}" y="{y + h * 0.54 + 13:.1f}" font-size="10" font-weight="600" fill="{st["subFg"]}" text-anchor="middle">{esc(n["subtitle"])}</text>'
                f'</g>'
            )
        else:
            svg_parts.append(
                f'  <g class="{cls}" data-id="{esc(n["id"])}">'
                f'<rect class="box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
                f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 4:.1f}" font-size="11.5" font-weight="700" fill="{fg}" text-anchor="middle">{esc(n["entity"])}</text>'
                f'</g>'
            )

    svg_parts.extend(edge_labels_svg)

    # 5. Optional Node Quick Entity + Config + Enum corner icons (default-hidden via CSS, toggled by top-bar button)
    entity_ids_set = {c["id"] for c in concepts_list if c.get("cat") == "entity" and c.get("id")}
    enum_ids_set = {c["id"] for c in concepts_list if c.get("cat") == "enum" and c.get("id")}
    node_quick_map = {}
    for n in nodes_list:
        nid = n["id"]
        # Entities: explicit quickEntities[] first, else auto-derive from linked entity concepts
        if "quickEntities" in n:
            ents = [e for e in (n.get("quickEntities") or []) if e in entity_ids_set]
        else:
            ents = [c["id"] for c in concepts_list if c.get("cat") == "entity" and nid in (c.get("nodes") or [])]
        # Configs: explicit quickConfigs[] first, else auto-derive from node configRef/configRefs + linked config concepts
        if "quickConfigs" in n:
            cfgs = [k for k in (n.get("quickConfigs") or []) if k in configs_map]
        else:
            cfgs = []
            if n.get("configRef") and n["configRef"] in configs_map:
                cfgs.append(n["configRef"])
            for k in n.get("configRefs") or []:
                if k in configs_map and k not in cfgs:
                    cfgs.append(k)
            for c in concepts_list:
                if c.get("cat") == "config" and nid in (c.get("nodes") or []):
                    for k in ([c["configRef"]] if c.get("configRef") else []) + list(c.get("configRefs") or []):
                        if k in configs_map and k not in cfgs:
                            cfgs.append(k)
        # Enums: explicit quickEnums[] first, else auto-derive from linked enum concepts
        if "quickEnums" in n:
            enms = [e for e in (n.get("quickEnums") or []) if e in enum_ids_set]
        else:
            enms = [c["id"] for c in concepts_list if c.get("cat") == "enum" and nid in (c.get("nodes") or [])]
        ents = list(dict.fromkeys(ents))
        cfgs = list(dict.fromkeys(cfgs))
        enms = list(dict.fromkeys(enms))
        if ents or cfgs or enms:
            node_quick_map[nid] = {"entities": ents, "configs": cfgs, "enums": enms}

    if node_quick_map:
        # Single unified quick icon per node is lazy-rendered on first toggle click via <use href="#ico-nq"/>
        svg_parts.append('  <g id="node-quick-icons"></g>')

    svg_parts.append('</svg>')

    # Dynamic HUD fragments
    stat_pills_html = ['<button class="stat-pill active" data-cat="all">全部 <span id="cnt-all">0</span></button>']
    for cat_key, cfg in cat_config.items():
        stat_pills_html.append(
            f'<button class="stat-pill" data-cat="{esc(cat_key)}">{esc(cfg["label"])} <span id="cnt-{esc(cat_key)}">0</span></button>'
        )

    lane_btns_html = [
        f'<button class="btn" data-focus-lane="{esc(l["id"])}">{esc(l.get("shortLabel", l["label"]))}</button>'
        for l in lanes
    ]
    legend_html = [
        f'<div class="leg-item"><span class="leg-dot" style="background:{esc(_pick_readable_fg("#ffffff", [l.get("badgeFg"), l.get("badgeBg"), l.get("border"), "#3b82f6"], fallback="#3b82f6", min_ratio=2.5))}"></span>{esc(l.get("shortLabel", l["label"]))}</div>'
        for l in lanes
    ]

    tpl_path = Path(__file__).resolve().parent.parent / "assets" / "canvas_template.html"
    tpl = tpl_path.read_text(encoding="utf-8")

    logic_btn_html, logic_modal_html = render_logic_explainers(logic_explainers, configs_map)
    mainline_toggle_btn = (
        '<button class="btn" id="btn-toggle-mainline" '
        'title="只高亮核心业务主线，淡化配置表与辅助节点，快速理清主流程">仅看主线</button>'
        if len(mainline_node_ids) < len(nodes_list) else ""
    )
    quick_toggle_btn = (
        '<button class="btn" id="btn-toggle-quick-icons" '
        'title="显隐节点右上角实体/配置/枚举快捷图标（默认隐藏保持画布清爽）">快捷图标</button>'
        if node_quick_map else ""
    )

    atlas_bundle = {
        "LANES": lanes,
        "NODES": nodes_by_id,
        "CONCEPTS": concepts_list,
        "EDGES": edges_map,
        "SERVICES": services_map,
        "CAT_CONFIG": cat_config,
        "CONFIG_STORE": configs_map,
        "NODE_QUICK_MAP": node_quick_map,
        "LOGIC_HTML": logic_modal_html,
    }
    payload_json = json.dumps(atlas_bundle, ensure_ascii=False, separators=(",", ":"))
    if plain:
        payload_gz_b64 = ""
        payload_plain_js = payload_json.replace("</", "<\\/")
        compress_note = "plain"
    else:
        gz_bytes = gzip.compress(payload_json.encode("utf-8"), compresslevel=9, mtime=0)
        payload_gz_b64 = base64.b64encode(gz_bytes).decode("ascii")
        payload_plain_js = "null"
        compress_note = f"gzip+b64 {len(payload_gz_b64)} B (from {len(payload_json.encode('utf-8'))} B)"

    replacements = {
        "__TITLE__": esc(meta.get("title", "Flow Atlas")),
        "__MAINLINE_BTN__": mainline_toggle_btn,
        "__LOGIC_BTN__": logic_btn_html,
        "__QUICK_TOGGLE_BTN__": quick_toggle_btn,
        "__SUBTITLE__": esc(meta.get("subtitle", "实体 · 配置 · ID · 流程全景视图")),
        "__STAT_PILLS__": "\n    ".join(stat_pills_html),
        "__LANE_FOCUS_BTNS__": "\n  ".join(lane_btns_html),
        "__LEGEND_ITEMS__": "\n  ".join(legend_html),
        "__SVG_CONTENT__": "\n".join(svg_parts),
        "__META_JSON__": json.dumps(meta, ensure_ascii=False, separators=(",", ":")),
        "__ATLAS_PAYLOAD_GZ__": payload_gz_b64,
        "__ATLAS_PAYLOAD_PLAIN__": payload_plain_js,
    }
    out_html = tpl
    for k, v in replacements.items():
        out_html = out_html.replace(k, v)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    out_bytes = len(out_html.encode("utf-8"))
    summary = {
        "output": str(out_path.resolve()),
        "bytes": out_bytes,
        "chars": len(out_html),
        "compression": compress_note,
        "counts": {
            "lanes": len(lanes),
            "services": len(services_list),
            "nodes": len(nodes_list),
            "edges": len(edges_list),
            "concepts": len(concepts_list),
            "configs": len(configs_map),
            "logic_tabs": len(logic_explainers),
        },
    }
    if not quiet:
        print(
            f"Rendered {out_path} ({out_bytes} bytes / {len(out_html)} chars, {compress_note}): "
            f"{len(lanes)} lanes, {len(services_list)} services, "
            f"{len(nodes_list)} nodes, {len(edges_list)} edges, {len(concepts_list)} concepts, "
            f"{len(configs_map)} configs, {len(logic_explainers)} logic tabs"
        )
    return summary


def render(spec_path: Path, out_path: Path, plain: bool = False, auto_layout: bool = False, force_layout: bool = False, quiet: bool = False) -> dict:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if auto_layout or force_layout:
        from layout_flow import layout_spec
        spec = layout_spec(spec, force=force_layout)
    return render_spec(spec, out_path, plain=plain, quiet=quiet)


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile a flow-spec.json into a standalone interactive Flow Atlas HTML file")
    ap.add_argument("spec", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--plain", action="store_true", help="Embed uncompressed JSON payload instead of gzip+base64")
    ap.add_argument("--auto-layout", action="store_true", help="Compute deterministic coordinates for unpositioned lanes/nodes/edges")
    ap.add_argument("--force-layout", action="store_true", help="Recompute coordinates for all lanes/nodes/edges even if already set")
    args = ap.parse_args()
    render(args.spec, args.output, plain=args.plain, auto_layout=args.auto_layout, force_layout=args.force_layout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
