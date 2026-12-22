#!/usr/bin/env python3
"""
Validate a flow-spec.json before rendering to HTML.
Exits 0 if valid (warnings allowed), exits 1 on hard errors.

Usage:
  python3 validate_flow.py <spec.json> [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _geom import (  # noqa: E402
    SVC_BADGE_PROTRUSION,
    auto_edge_points,
    best_label_pos,
    compute_service_box,
    edge_label_rect,
    est_text_width,
    host_segment_for_label,
    lane_badge_rect,
    rect_contains,
    rect_gap,
    rects_overlap,
    seg_crosses_rect,
    service_badge_rect,
    spine_capsule_rect,
)

FORBIDDEN_BADGES = ("[补]", "[旧]", "[待]", "[TBD]", "TODO")
VALID_MODES = ("standard", "deep")
STOP_ALIAS = {
    "id", "txt", "go", "php", "proto", "html", "conf", "yaml", "yml",
    "key", "value", "type", "status", "name", "url", "code", "json",
    "mysql", "mongo", "apollo", "config", "option", "final", "raw", "map",
}
PSEUDOCODE_LANG_NOISE = (
    (r":=\s*range\b", "Go ':= range' syntax"),
    (r"\bfunc\s*\(", "Go 'func(...)' closure syntax"),
    (r"(?m)^\s*def\s+\w+\s*\(", "Python 'def ...' syntax"),
    (r"(?m)^\s*(?:public|private|protected)\s+", "Java/C++ access modifier"),
)
FAKE_CONFIG_PATTERNS = (
    (r"(?m)^\s*(?:\.\.\.|…)\s*,?\s*$", "ellipsis truncation line ('...')"),
    (r"//\s*(?:节选|示例|省略|略|demo)", "comment indicates truncated/demo config"),
    (r"\bexample\.com\b", "placeholder domain 'example.com'"),
    (r"\bTODO\b", "unfinished 'TODO' marker"),
)
SECRET_URI_RE = re.compile(
    r"\b(?:mongodb(?:\+srv)?|mysql|postgres(?:ql)?|redis(?:s)?|amqp(?:s)?)://([^/\s:@\"']+):([^/\s@\"']+)@",
    re.I,
)
SECRET_PLACEHOLDER_RE = re.compile(
    r"^(?:<[^>]+>|\$\{[^}]+\}|\{\{[^}]+\}\}|\*{3,}|x{3,}|redacted|masked|secret|password|pass|pwd|changeme|placeholder|your[_-].+)$",
    re.I,
)
SECRET_LITERAL_PATTERNS = (
    (r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----", "embedded PEM private key"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key id (AKIA...)"),
    (r"\bgh[pousr]_[A-Za-z0-9]{20,}\b", "GitHub personal/OAuth token"),
    (r"\bsk-[A-Za-z0-9_-]{20,}\b", "API secret key (sk-...)"),
    (r"\bBearer\s+(?!<[^>]+>|\$\{|\{\{|\*{3,}|your[_-]|redacted|token\b)[A-Za-z0-9._~+/=-]{20,}", "plaintext Bearer token"),
)
LONG_NOSPACE_TOKEN_THRESHOLD = 44
_NON_CJK_RUN_RE = re.compile(rf"[^\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]{{{LONG_NOSPACE_TOKEN_THRESHOLD},}}")
_PLAIN_PATH_RE = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+(?::\d+(?:-\d+)?)?$")


def _find_long_nospace_tokens(text: str) -> list[str]:
    """Return long non-CJK non-whitespace runs that can overflow modal cards (excluding URLs and plain file paths)."""
    if not text:
        return []
    hits = []
    for m in _NON_CJK_RUN_RE.finditer(text):
        tok = m.group(0).strip("`'\"(),;:")
        if len(tok) < LONG_NOSPACE_TOKEN_THRESHOLD:
            continue
        if tok.startswith(("http://", "https://")) or _PLAIN_PATH_RE.fullmatch(tok):
            continue
        hits.append(tok)
    return hits


def check_secret_leak(owner_label, text, errors):
    """Hard-block high-confidence plaintext credentials before embedding into standalone HTML."""
    if not text:
        return
    for m in SECRET_URI_RE.finditer(text):
        pwd = m.group(2).strip()
        if pwd and not SECRET_PLACEHOLDER_RE.match(pwd):
            errors.append(
                f"{owner_label} contains plaintext credential in connection URI — replace password with a placeholder such as '<redacted>'"
            )
            return
    for pat, reason in SECRET_LITERAL_PATTERNS:
        if re.search(pat, text):
            errors.append(
                f"{owner_label} contains {reason} — redact sensitive credentials before rendering shareable HTML"
            )
            return


def check_fake_config(owner_label, text, warnings):
    if not text:
        return
    for pat, reason in FAKE_CONFIG_PATTERNS:
        if re.search(pat, text, flags=re.I):
            warnings.append(f"{owner_label} looks truncated or synthetic ({reason}) — use complete real config")
            return


def validate_flow_and_pseudocode(
    owner_label,
    obj,
    errors,
    warnings,
    configs_pool=None,
    entity_ids=None,
    enum_ids=None,
    config_concept_ids=None,
    allow_concept_config_ref=False,
    node_ids=None,
):
    flow = obj.get("flow")
    if flow is not None:
        if not isinstance(flow, list):
            errors.append(f"{owner_label} 'flow' must be a list")
        else:
            prev_depth = 0
            for idx, step in enumerate(flow):
                if isinstance(step, str):
                    if not step.strip():
                        warnings.append(f"{owner_label} flow[{idx}] is empty string")
                    if re.search(r"\bStep\s*\d+\b", step):
                        warnings.append(f"{owner_label} flow[{idx}] uses meaningless 'StepN' label — replace with domain-meaningful name")
                    prev_depth = 0
                elif isinstance(step, dict):
                    step_text = str(step.get("text", "")).strip()
                    step_tag = str(step.get("tag", "")).strip()
                    if not step_text:
                        errors.append(f"{owner_label} flow[{idx}] missing non-empty 'text'")
                    depth = step.get("depth", 0)
                    if not isinstance(depth, int) or isinstance(depth, bool) or not (0 <= depth <= 3):
                        errors.append(f"{owner_label} flow[{idx}] invalid 'depth'={depth!r} (expected int 0..3)")
                    else:
                        if idx == 0 and depth > 0:
                            warnings.append(f"{owner_label} flow[0] starts with depth={depth} (>0) — first step should be depth=0")
                        elif idx > 0 and depth > prev_depth + 1:
                            warnings.append(f"{owner_label} flow[{idx}] jumps depth {prev_depth}->{depth} — indent by at most 1 level per loop/branch")
                        if depth > 0 and re.search(r"在?迭代器回调内|回调内(?:紧接)?执行", step_text):
                            warnings.append(f"{owner_label} flow[{idx}] repeats iterator-callback phrasing inside indented loop body — declare the iterator as the loop header")
                        prev_depth = depth
                    if re.search(r"\bStep\s*\d+\b", f"{step_tag} {step_text}"):
                        warnings.append(f"{owner_label} flow[{idx}] uses meaningless 'StepN' label — replace with domain-meaningful name")
                    for long_tok in _find_long_nospace_tokens(step_text)[:2]:
                        warnings.append(
                            f"{owner_label} flow[{idx}] contains long non-breaking token ({len(long_tok)} chars) "
                            f"'{long_tok[:28]}...' — insert spaces or separators to avoid modal overflow"
                        )
                    node_ref = step.get("nodeRef")
                    if node_ref is not None:
                        if not isinstance(node_ref, str) or not node_ref.strip():
                            errors.append(f"{owner_label} flow[{idx}].nodeRef must be a non-empty string")
                        elif node_ids is not None and node_ref not in node_ids:
                            errors.append(f"{owner_label} flow[{idx}].nodeRef references unknown node '{node_ref}'")
                    uses = step.get("uses")
                    if uses is not None:
                        if not isinstance(uses, list):
                            errors.append(f"{owner_label} flow[{idx}].uses must be a list")
                        else:
                            for uidx, u in enumerate(uses):
                                if not isinstance(u, dict):
                                    errors.append(f"{owner_label} flow[{idx}].uses[{uidx}] must be an object")
                                    continue
                                ukind = u.get("kind")
                                uref = u.get("ref")
                                if ukind not in ("entity", "config", "enum"):
                                    errors.append(f"{owner_label} flow[{idx}].uses[{uidx}] invalid kind={ukind!r} (expected entity|config|enum)")
                                    continue
                                if not str(uref or "").strip():
                                    errors.append(f"{owner_label} flow[{idx}].uses[{uidx}] missing 'ref'")
                                    continue
                                if ukind == "entity" and entity_ids is not None and uref not in entity_ids:
                                    errors.append(f"{owner_label} flow[{idx}].uses[{uidx}] unknown entity ref '{uref}'")
                                elif ukind == "enum" and enum_ids is not None and uref not in enum_ids:
                                    errors.append(f"{owner_label} flow[{idx}].uses[{uidx}] unknown enum ref '{uref}'")
                                elif ukind == "config" and configs_pool is not None and uref not in configs_pool:
                                    if config_concept_ids is not None and uref in config_concept_ids:
                                        if not allow_concept_config_ref:
                                            errors.append(
                                                f"{owner_label} flow[{idx}].uses[{uidx}] config ref '{uref}' points to a concept id "
                                                f"instead of a top-level configs{{}} key — reference a key in configs{{}} "
                                                f"(or pass --allow-concept-config-ref)"
                                            )
                                    else:
                                        errors.append(f"{owner_label} flow[{idx}].uses[{uidx}] unknown config ref '{uref}'")
                                note_txt = str(u.get("note", "")).strip()
                                if not note_txt:
                                    warnings.append(f"{owner_label} flow[{idx}].uses[{uidx}] missing usage 'note'")
                                else:
                                    for long_tok in _find_long_nospace_tokens(note_txt)[:1]:
                                        warnings.append(
                                            f"{owner_label} flow[{idx}].uses[{uidx}] note contains long non-breaking token "
                                            f"({len(long_tok)} chars) '{long_tok[:28]}...' — insert spaces to avoid modal overflow"
                                        )
                    sample = step.get("sample")
                    if sample is not None:
                        if not isinstance(sample, dict) or not isinstance(sample.get("blocks"), list) or not sample["blocks"]:
                            errors.append(f"{owner_label} flow[{idx}].sample must be an object with non-empty 'blocks[]'")
                        else:
                            for bidx, blk in enumerate(sample["blocks"]):
                                if not isinstance(blk, dict) or not str(blk.get("label", "")).strip() or not str(blk.get("code", "")).strip():
                                    errors.append(f"{owner_label} flow[{idx}].sample.blocks[{bidx}] requires non-empty 'label' and 'code'")
                                else:
                                    check_secret_leak(f"{owner_label} flow[{idx}].sample.blocks[{bidx}]", str(blk.get("code", "")), errors)
                else:
                    errors.append(f"{owner_label} flow[{idx}] must be string or object")

    pc = obj.get("pseudocode")
    if pc is not None:
        if not isinstance(pc, str) or not pc.strip():
            warnings.append(f"{owner_label} 'pseudocode' is empty")
        else:
            for pat, desc in PSEUDOCODE_LANG_NOISE:
                if re.search(pat, pc):
                    warnings.append(
                        f"{owner_label} 'pseudocode' contains {desc} — prefer language-agnostic Chinese pseudocode (← / 如果…则…结束如果 / 对于…执行…结束对于)"
                    )
                    break


def validate_spec(spec: dict, *, allow_concept_config_ref: bool = False) -> dict:
    """Validate an in-memory flow-spec dict and return a structured report."""
    errors = []
    warnings = []

    meta = spec.get("meta") or {}
    if not meta.get("title"):
        errors.append("meta.title is required")

    mode = meta.get("mode", "standard")
    if mode not in VALID_MODES:
        errors.append(f"meta.mode must be one of {VALID_MODES}, got {mode!r}")
        mode = "standard"

    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    services = spec.get("services", [])
    concepts = spec.get("concepts", [])
    lanes = spec.get("lanes", [])
    configs = spec.get("configs") or {}
    spine_list = spec.get("spine", []) or []

    if configs and not isinstance(configs, dict):
        errors.append("top-level 'configs' must be an object mapping key -> config entry")
        configs = {}
    for ck, cv in configs.items():
        if not isinstance(cv, dict):
            errors.append(f"configs['{ck}'] must be an object")
            continue
        if not str(cv.get("source", "")).strip():
            errors.append(f"configs['{ck}'] missing 'source' (concrete storage location)")
        content_val = str(cv.get("content", "")).strip()
        if not content_val:
            errors.append(f"configs['{ck}'] missing non-empty 'content'")
        else:
            check_secret_leak(f"configs['{ck}']", content_val, errors)
            check_fake_config(f"configs['{ck}']", content_val, warnings)

    def _check_cfg_refs(owner_label, obj):
        refs = []
        if obj.get("configRef"):
            refs.append(obj["configRef"])
        if obj.get("configRefs"):
            if not isinstance(obj["configRefs"], list):
                errors.append(f"{owner_label} 'configRefs' must be a list")
            else:
                refs.extend(obj["configRefs"])
        for rk in refs:
            if rk not in configs:
                errors.append(f"{owner_label} references unknown configRef '{rk}' (not in top-level configs)")
        return refs

    if not lanes:
        errors.append("at least 1 lane is required in lanes[]")
    if not nodes:
        errors.append("at least 1 node is required in nodes[]")

    lanes_by_id = {}
    lanes_by_label = {}
    for l in lanes:
        lid = l.get("id")
        if not lid:
            errors.append("lane missing id")
            continue
        for req in ("label", "x", "y", "w", "h"):
            if req not in l:
                errors.append(f"lane {lid} missing required field '{req}' (run layout_flow.py or build_atlas.py --auto-layout)")
        lanes_by_id[lid] = l
        if l.get("label"):
            lanes_by_label[l["label"]] = l

    entity_ids_all = {c.get("id") for c in concepts if c.get("cat") == "entity" and c.get("id")}
    enum_ids_all = {c.get("id") for c in concepts if c.get("cat") == "enum" and c.get("id")}
    config_concept_ids_all = {c.get("id") for c in concepts if c.get("cat") == "config" and c.get("id")}

    # Map node -> service id for cross-service edge detection
    node_to_svc = {}
    for s in services:
        sid = s.get("id")
        if sid:
            for nid in s.get("nodes", []) or []:
                node_to_svc[nid] = sid

    # 1. Node uniqueness, required fields & text-fit check
    has_explicit_mainline = any("mainline" in n for n in nodes)
    node_ids = {}
    for n in nodes:
        nid = n.get("id")
        if not nid:
            errors.append("node missing id")
            continue
        if nid in node_ids:
            errors.append(f"duplicate node id: {nid}")
        node_ids[nid] = n
        for req in ("entity", "name", "kind", "x", "y", "w", "h"):
            if req not in n:
                hint = " (run layout_flow.py or build_atlas.py --auto-layout)" if req in ("x", "y", "w", "h") else ""
                errors.append(f"node {nid} missing required field '{req}'{hint}")
        for bad in FORBIDDEN_BADGES:
            if bad in str(n.get("entity", "")) or bad in str(n.get("subtitle", "")):
                errors.append(f"node {nid} contains forbidden canvas badge '{bad}' — move details into modal")
        n_refs = _check_cfg_refs(f"node {nid}", n)
        if "quickEntities" in n:
            if not isinstance(n["quickEntities"], list):
                errors.append(f"node {nid} 'quickEntities' must be a list")
            else:
                for qent in n["quickEntities"]:
                    if qent not in entity_ids_all:
                        errors.append(f"node {nid} quickEntities references unknown entity concept '{qent}'")
        if "quickConfigs" in n:
            if not isinstance(n["quickConfigs"], list):
                errors.append(f"node {nid} 'quickConfigs' must be a list")
            else:
                for qk in n["quickConfigs"]:
                    if qk not in configs:
                        errors.append(f"node {nid} quickConfigs references unknown config key '{qk}'")
        if "quickEnums" in n:
            if not isinstance(n["quickEnums"], list):
                errors.append(f"node {nid} 'quickEnums' must be a list")
            else:
                for qe in n["quickEnums"]:
                    if qe not in enum_ids_all:
                        errors.append(f"node {nid} quickEnums references unknown enum concept '{qe}'")
        if n.get("kind") == "config":
            if not str(n.get("source", "")).strip() and not n_refs:
                errors.append(f"config node {nid} missing 'source' (must specify concrete storage location)")
            code_val = str(n.get("code", "")).strip()
            if not code_val and not n_refs:
                errors.append(f"config node {nid} missing 'configRef' or 'code' (must provide real full config)")
            elif code_val:
                check_fake_config(f"config node {nid}", code_val, warnings)
        if not str(n.get("plain", "")).strip() and not n.get("container"):
            if mode == "deep" or n.get("milestone") or n.get("kind") in ("entity", "config", "hub"):
                warnings.append(f"node {nid} missing 'plain' (plain-language explanation)")
        if re.search(r"\bStep\s*\d+\b", f"{n.get('plain', '')} {n.get('desc', '')}"):
            warnings.append(f"node {nid} plain/desc uses meaningless 'StepN' label — replace with domain-meaningful name")
        is_mainline_node = bool(n.get("mainline")) if has_explicit_mainline else (n.get("kind") != "config")
        if is_mainline_node and n.get("kind") == "process" and not n.get("container"):
            check_process_detail = (mode == "deep") or bool(n.get("milestone"))
            if check_process_detail:
                if not n.get("flow"):
                    warnings.append(f"mainline process node {nid} missing 'flow' steps")
                if not str(n.get("inputs", "")).strip() or not str(n.get("outputs", "")).strip():
                    warnings.append(f"mainline process node {nid} missing 'inputs' or 'outputs' handoff")
        if "w" in n:
            ent_w = est_text_width(n.get("entity", ""), 12)
            if ent_w > n["w"] - 14:
                warnings.append(f"node {nid} entity text '{n.get('entity')}' (~{ent_w:.0f}px) overflows box width {n['w']}px")
            if n.get("subtitle"):
                sub_w = est_text_width(n["subtitle"], 10) + 18
                if sub_w > n["w"] - 12:
                    warnings.append(f"node {nid} subtitle '{n['subtitle']}' (~{sub_w:.0f}px) overflows box width {n['w']}px")
        if all(k in n for k in ("x", "y", "w", "h")):
            lane_ref = lanes_by_id.get(n.get("lane")) or lanes_by_label.get(n.get("lane"))
            if lane_ref and all(k in lane_ref for k in ("x", "y", "w", "h")):
                l_outer = (lane_ref["x"] - 2, lane_ref["y"] - 2, lane_ref["w"] + 4, lane_ref["h"] + 4)
                n_rect = (n["x"], n["y"], n["w"], n["h"])
                if not rect_contains(l_outer, n_rect):
                    warnings.append(f"node {nid} extends outside its lane '{lane_ref['id']}'")
        validate_flow_and_pseudocode(
            f"node {nid}", n, errors, warnings,
            configs_pool=configs, entity_ids=entity_ids_all,
            enum_ids=enum_ids_all, config_concept_ids=config_concept_ids_all,
            allow_concept_config_ref=allow_concept_config_ref,
            node_ids=node_ids,
        )

    # 1b. Lane stage-detail validation (optional flow / pseudocode / configRefs)
    for l in lanes:
        lid = l.get("id")
        if not lid:
            continue
        _check_cfg_refs(f"lane {lid}", l)
        validate_flow_and_pseudocode(
            f"lane {lid}", l, errors, warnings,
            configs_pool=configs, entity_ids=entity_ids_all,
            enum_ids=enum_ids_all, config_concept_ids=config_concept_ids_all,
            allow_concept_config_ref=allow_concept_config_ref,
            node_ids=node_ids,
        )

    # 2. Sibling node overlap & breathing spacing check
    n_list = list(node_ids.values())
    leaf_nodes = [n for n in n_list if not n.get("container") and all(k in n for k in ("x", "y", "w", "h"))]
    for i in range(len(n_list)):
        for j in range(i + 1, len(n_list)):
            a, b = n_list[i], n_list[j]
            if not all(k in a for k in ("x", "y", "w", "h")) or not all(k in b for k in ("x", "y", "w", "h")):
                continue
            ra = (a["x"], a["y"], a["w"], a["h"])
            rb = (b["x"], b["y"], b["w"], b["h"])
            if rects_overlap(ra, rb):
                if (a.get("container") and rect_contains(ra, rb)) or (b.get("container") and rect_contains(rb, ra)):
                    continue
                errors.append(f"nodes overlap: {a['id']} {ra} vs {b['id']} {rb}")

    # Vertical spacing within same column & column density
    cols = {}
    for n in leaf_nodes:
        col_key = round(n["x"] / 16) * 16
        cols.setdefault(col_key, []).append(n)
    for col_x, col_nodes in sorted(cols.items()):
        col_nodes.sort(key=lambda item: item["y"])
        if len(col_nodes) > 6:
            warnings.append(f"column near x={col_x} packs {len(col_nodes)} nodes (>6) — consider widening canvas or merging nodes")
        for i in range(len(col_nodes) - 1):
            a, b = col_nodes[i], col_nodes[i + 1]
            vgap = b["y"] - (a["y"] + a["h"])
            if 0 <= vgap < 24:
                warnings.append(f"tight vertical gap ({vgap}px < 24px) between {a['id']} and {b['id']}")

    # Canvas density check
    positioned_lanes = [l for l in lanes if all(k in l for k in ("x", "y", "w", "h"))]
    canvas_w = meta.get("width") or (max((l["x"] + l["w"] for l in positioned_lanes), default=1600) + 24)
    canvas_h = meta.get("height") or (max((l["y"] + l["h"] for l in positioned_lanes), default=720) + 24)
    if canvas_w > 0 and canvas_h > 0 and leaf_nodes:
        fill_ratio = sum(n["w"] * n["h"] for n in leaf_nodes) / (canvas_w * canvas_h)
        if fill_ratio > 0.30:
            warnings.append(
                f"canvas looks crowded: leaf node fill ratio is {fill_ratio * 100:.1f}% (>30%) — increase spacing or canvas size"
            )

    # 3. Edge referential integrity, node-crossing check, label density & collision check
    edge_ids = set()
    labeled_edges = []
    label_boxes = []
    for e in edges:
        eid = e.get("id")
        if not eid:
            errors.append("edge missing id")
            continue
        if eid in edge_ids:
            errors.append(f"duplicate edge id: {eid}")
        edge_ids.add(eid)
        if e.get("from") not in node_ids:
            errors.append(f"edge {eid} references unknown from node '{e.get('from')}'")
            continue
        if e.get("to") not in node_ids:
            errors.append(f"edge {eid} references unknown to node '{e.get('to')}'")
            continue

        has_edge_explain = bool(e.get("flow") or e.get("desc") or e.get("plain"))
        if not has_edge_explain:
            from_svc = node_to_svc.get(e["from"])
            to_svc = node_to_svc.get(e["to"])
            is_cross_svc = bool(from_svc and to_svc and from_svc != to_svc)
            if e.get("label") or is_cross_svc:
                warnings.append(f"edge {eid} has neither 'flow', 'desc', nor 'plain' — add brief transition summary for labeled/cross-service edge")

        validate_flow_and_pseudocode(
            f"edge {eid}", e, errors, warnings,
            configs_pool=configs, entity_ids=entity_ids_all,
            enum_ids=enum_ids_all, config_concept_ids=config_concept_ids_all,
            allow_concept_config_ref=allow_concept_config_ref,
        )

        src_node, dst_node = node_ids[e["from"]], node_ids[e["to"]]
        if not all(k in src_node for k in ("x", "y", "w", "h")) or not all(k in dst_node for k in ("x", "y", "w", "h")):
            continue
        pts = e.get("points") or auto_edge_points(src_node, dst_node)
        for i in range(len(pts) - 1):
            for n in leaf_nodes:
                if n["id"] in (e["from"], e["to"]):
                    continue
                if seg_crosses_rect(pts[i], pts[i + 1], (n["x"], n["y"], n["w"], n["h"])):
                    errors.append(
                        f"edge {eid} segment {pts[i]}->{pts[i + 1]} crosses node '{n['id']}' — route around with explicit points"
                    )
                    break

        if e.get("label"):
            labeled_edges.append(eid)
            lpos = e.get("labelPos") or best_label_pos(pts)
            lrect = edge_label_rect(e["label"], lpos)
            for n in leaf_nodes:
                if rects_overlap(lrect, (n["x"], n["y"], n["w"], n["h"]), tol=1):
                    warnings.append(f"edge label '{e['label']}' ({eid}) overlaps node '{n['id']}' — set explicit labelPos or omit label")
                    break
            _p0, _p1, seg_len, is_h = host_segment_for_label(pts, lpos)
            if is_h and seg_len > 0 and lrect[2] > seg_len - 12:
                warnings.append(
                    f"edge label '{e['label']}' ({eid}) width {lrect[2]:.0f}px is tight for horizontal segment ({seg_len:.0f}px) — widen gap, shorten label, or move labelPos"
                )
            label_boxes.append((eid, e["label"], lrect))

    if len(labeled_edges) > 15 and edges and (len(labeled_edges) / len(edges)) > 0.45:
        warnings.append(
            f"too many edge labels ({len(labeled_edges)}/{len(edges)}, {len(labeled_edges)/len(edges)*100:.0f}% > 45%) — keep labels for cross-stage/branch edges only"
        )
    for i in range(len(label_boxes)):
        for j in range(i + 1, len(label_boxes)):
            if rects_overlap(label_boxes[i][2], label_boxes[j][2], tol=0):
                warnings.append(
                    f"edge labels overlap: '{label_boxes[i][1]}' ({label_boxes[i][0]}) vs '{label_boxes[j][1]}' ({label_boxes[j][0]})"
                )

    # 4. Service boundary integrity, overlap (ERROR) & breathing-gap check
    if len(services) > 16:
        warnings.append(f"too many service boxes ({len(services)} > 16) — group tightly related single-node modules to reduce visual clutter")

    svc_boxes = []
    svc_objs = {}
    for s in services:
        sid = s.get("id")
        if not sid:
            errors.append("service missing id")
            continue
        svc_objs[sid] = s
        for nid in s.get("nodes", []):
            if nid not in node_ids:
                errors.append(f"service {sid} references unknown node '{nid}'")
        if all(k in s for k in ("x", "y", "w", "h")):
            sx, sy, sw, sh = s["x"], s["y"], s["w"], s["h"]
        else:
            members = [node_ids[nid] for nid in s.get("nodes", []) if nid in node_ids and all(k in node_ids[nid] for k in ("x", "y", "w", "h"))]
            if not members:
                continue
            sx, sy, sw, sh = compute_service_box(s, node_ids)
        outer = (sx, sy - SVC_BADGE_PROTRUSION, sw, sh + SVC_BADGE_PROTRUSION)
        svc_boxes.append((sid, outer, (sx, sy, sw, sh)))
        svc_name = str(s.get("name", ""))
        has_mixed_svc_name = bool(
            re.search(r"[A-Za-z0-9_-]+(?:service|svc|server|worker|gateway|engine|scheduler|adapter|processor|api|proxy|daemon)\s*[/+]\s*[A-Za-z0-9_-]+", svc_name, re.I)
            or re.search(r"[A-Za-z0-9_-]+\s*[/+]\s*[A-Za-z0-9_-]+(?:service|svc|server|worker|gateway|engine|scheduler|adapter|processor|api|proxy|daemon)\b", svc_name, re.I)
        )
        if has_mixed_svc_name:
            warnings.append(
                f"service {sid} name '{svc_name}' appears to mix multiple deployed services — split into one dashed box per deployed service"
            )
        need_bw = est_text_width(svc_name, 9.5) + 18
        if need_bw > sw - 8:
            warnings.append(f"service {sid} badge '{svc_name}' (~{need_bw:.0f}px) overflows box width {sw}px")

    for i in range(len(svc_boxes)):
        for j in range(i + 1, len(svc_boxes)):
            if rects_overlap(svc_boxes[i][1], svc_boxes[j][1]):
                errors.append(
                    f"service boxes overlap (including top badge): {svc_boxes[i][0]} {svc_boxes[i][2]} vs {svc_boxes[j][0]} {svc_boxes[j][2]}"
                )
            else:
                gap = rect_gap(svc_boxes[i][1], svc_boxes[j][1])
                if gap < 22:
                    warnings.append(
                        f"service boxes too close (gap {gap:.0f}px < 22px): {svc_boxes[i][0]} vs {svc_boxes[j][0]}"
                    )

    # 4b. Badge collision checks: service badge vs lane badge / spine, and edge label vs badges
    lane_badges = []
    for l in positioned_lanes:
        lane_badges.append((l.get("id", "?"), lane_badge_rect(l)))

    spine_boxes = []
    for idx, sp in enumerate(spine_list):
        if positioned_lanes or all(k in sp for k in ("x", "y", "w", "h")):
            spine_boxes.append((sp.get("title") or sp.get("label") or f"spine#{idx}", spine_capsule_rect(sp, idx, lanes_by_id)))

    service_badges = []
    for sid, _outer, box in svc_boxes:
        s_obj = svc_objs.get(sid, {})
        s_brect = service_badge_rect(s_obj, box)
        service_badges.append((sid, s_brect))
        for lid, l_brect in lane_badges:
            if rects_overlap(s_brect, l_brect, tol=0):
                errors.append(
                    f"service badge '{sid}' collides with lane badge '{lid}' — leave >= 68px top clearance inside lane"
                )
        for sp_title, sp_rect in spine_boxes:
            if rects_overlap(s_brect, sp_rect, tol=0):
                errors.append(
                    f"service badge '{sid}' collides with spine capsule '{sp_title}'"
                )

    badge_rects = [(f"lane badge '{lid}'", r) for lid, r in lane_badges] + [
        (f"service badge '{sid}'", r) for sid, r in service_badges
    ]
    for eid, elbl, lrect in label_boxes:
        for bname, brect in badge_rects:
            if rects_overlap(lrect, brect, tol=0):
                errors.append(
                    f"edge label '{elbl}' ({eid}) collides with {bname} — move labelPos into open corridor"
                )

    # 5. Concept checks (dangling node refs, merged entities with '/')
    concept_ids = set()
    for c in concepts:
        cid = c.get("id")
        if not cid:
            errors.append("concept missing id")
            continue
        if cid in concept_ids:
            errors.append(f"duplicate concept id: {cid}")
        concept_ids.add(cid)
        for nid in c.get("nodes", []):
            if nid not in node_ids:
                errors.append(f"concept {cid} references unknown node '{nid}'")
        if c.get("cat") in ("entity", "config", "enum") and ("/" in c.get("name", "") or "&" in c.get("name", "")):
            errors.append(
                f"{c.get('cat')} concept '{c['name']}' merges multiple items with '/' or '&' — split into separate concepts"
            )
        c_refs = _check_cfg_refs(f"concept {cid}", c)
        if not str(c.get("plain", "")).strip():
            warnings.append(f"concept '{c.get('name', cid)}' missing 'plain' (plain-language explanation)")
        if c.get("cat") == "entity" and not c.get("source"):
            warnings.append(f"entity concept '{c.get('name')}' missing 'source' (file/table definition)")
        if c.get("cat") == "entity" and re.search(r"Id$", str(c.get("name", ""))):
            ent_blob = f"{c.get('plain', '')} {c.get('desc', '')} {c.get('code', '')}"
            if re.search(r"\b(?:map\[|Map<|dict\[|HashMap<)", ent_blob):
                warnings.append(
                    f"entity concept '{c.get('name')}' ends with 'Id' but describes a Map — normalize name (e.g. *Map/*Index) and keep legacy code var in 'alias'"
                )
        if "storage" in c:
            if not isinstance(c["storage"], list):
                errors.append(f"concept '{cid}' 'storage' must be a list")
            else:
                for sidx, st in enumerate(c["storage"]):
                    if not isinstance(st, dict) or not str(st.get("location", "")).strip():
                        errors.append(f"concept '{cid}' storage[{sidx}] must be an object with non-empty 'location'")
        if "fields" in c:
            if not isinstance(c["fields"], list):
                errors.append(f"concept '{cid}' 'fields' must be a list of [name, type, desc]")
            else:
                for fidx, row in enumerate(c["fields"]):
                    if not isinstance(row, list) or len(row) < 2 or not str(row[0]).strip():
                        errors.append(f"concept '{cid}' fields[{fidx}] must be [field, type, desc]")
        if c.get("cat") == "config":
            if not str(c.get("source", "")).strip() and not c_refs:
                errors.append(f"config concept '{c.get('name')}' missing 'source' (must specify concrete storage location)")
            code_val = str(c.get("code", "")).strip()
            if not code_val and not c_refs:
                errors.append(f"config concept '{c.get('name')}' missing 'configRef' or 'code' (must provide real full config)")
            elif code_val:
                if re.match(r"^(type\s+\w+\s+struct|struct\s+\w+|class\s+\w+)", code_val):
                    warnings.append(f"config concept '{c.get('name')}' uses a type/struct definition instead of actual config data")
                check_fake_config(f"config concept '{c.get('name')}'", code_val, warnings)

    # 5b. Global symbol auto-linking collision audit
    all_symbols = {}
    for c in concepts:
        cid = c.get("id")
        if not cid:
            continue
        alias_str = str(c.get("alias") or "")
        if re.search(r"\.(?:proto|go|py|ts|js|java|cc|cpp|h|sql):\d+", alias_str):
            warnings.append(f"concept {cid} alias '{alias_str}' contains file:line — move path/line into 'source' to avoid symbol pollution")
        if "{" in alias_str or "}" in alias_str or "*" in alias_str:
            warnings.append(
                f"concept {cid} alias '{alias_str}' contains brace/wildcard pattern — use distinct literal identifier(s) to avoid tokenized alias collisions"
            )

        def _reg_sym(tok, origin):
            if not tok or len(tok) < 3 or tok.lower() in STOP_ALIAS:
                return
            prev = all_symbols.get(tok)
            if prev and prev[0] != cid:
                errors.append(
                    f"symbol alias collision on '{tok}': claimed by concept '{prev[0]}' ({prev[1]}) and '{cid}' ({origin}) — split or clean alias"
                )
            elif not prev:
                all_symbols[tok] = (cid, origin)

        cname = str(c.get("name") or "").strip()
        if cname:
            _reg_sym(cname, "name")
            if "(" in cname:
                _reg_sym(cname.split("(")[0].strip(), "name_base")
        if c.get("cat") != "transform" and alias_str:
            for raw in re.findall(r"[A-Za-z][A-Za-z0-9_.-]{2,}", alias_str):
                clean = re.sub(r"\.txt$", "", raw, flags=re.I).strip(".")
                _reg_sym(raw, "alias")
                if clean != raw:
                    _reg_sym(clean, "alias")

    # 5c. logicExplainers[] validation
    logic_explainers = spec.get("logicExplainers", [])
    if logic_explainers:
        if not isinstance(logic_explainers, list):
            errors.append("logicExplainers must be a list")
        else:
            tab_ids = set()
            for idx, exp in enumerate(logic_explainers):
                if not isinstance(exp, dict):
                    errors.append(f"logicExplainers[{idx}] must be an object")
                    continue
                tid = exp.get("id")
                if not tid:
                    errors.append(f"logicExplainers[{idx}] missing 'id'")
                elif tid in tab_ids:
                    errors.append(f"duplicate logicExplainers tab id: {tid}")
                else:
                    tab_ids.add(tid)
                if not str(exp.get("tab", "")).strip():
                    errors.append(f"logicExplainers[{idx}] ({tid}) missing 'tab' title")
                if not str(exp.get("tldr", "")).strip():
                    errors.append(f"logicExplainers[{idx}] ({tid}) missing 'tldr' plain-language summary")
            for idx, exp in enumerate(logic_explainers):
                if not isinstance(exp, dict):
                    continue
                tid = exp.get("id", f"#{idx}")
                for jidx, j in enumerate(exp.get("jumps") or []):
                    jtype = j.get("type", "node")
                    jid = j.get("id", "")
                    if jtype == "node" and jid not in node_ids:
                        errors.append(f"logicExplainers[{tid}].jumps[{jidx}] references unknown node '{jid}'")
                    elif jtype == "concept" and jid not in concept_ids:
                        errors.append(f"logicExplainers[{tid}].jumps[{jidx}] references unknown concept '{jid}'")
                    elif jtype == "tab" and jid not in tab_ids:
                        errors.append(f"logicExplainers[{tid}].jumps[{jidx}] references unknown tab '{jid}'")
                for didx, demo in enumerate(exp.get("demos") or []):
                    for fidx, fcfg in enumerate(demo.get("foldableConfigs") or []):
                        if isinstance(fcfg, dict):
                            if fcfg.get("configRef"):
                                rk = fcfg["configRef"]
                                if rk not in configs:
                                    errors.append(f"logicExplainers[{tid}].demos[{didx}].foldableConfigs[{fidx}] references unknown configRef '{rk}'")
                            if idx > 0 and fcfg.get("open") is True:
                                warnings.append(
                                    f"logicExplainers[{tid}].demos[{didx}].foldableConfigs[{fidx}] sets open=true in a non-first hidden tab — prefer open=false to avoid eager hydration on initial load"
                                )

    # 5d. Cross-enum numeric code collision check
    num_enum_owners = {}
    for c in concepts:
        if c.get("cat") == "enum" and isinstance(c.get("values"), list):
            for row in c["values"]:
                if isinstance(row, list) and row:
                    val = str(row[0]).strip()
                    if re.fullmatch(r"-?\d+", val):
                        num_enum_owners.setdefault(val, []).append(c)
    warned_enum_pairs = set()
    for val, owners in num_enum_owners.items():
        if len(owners) > 1:
            pair_key = tuple(sorted(o["id"] for o in owners))
            if pair_key in warned_enum_pairs:
                continue
            warned_enum_pairs.add(pair_key)
            shared_vals = [v for v, os_ in num_enum_owners.items() if all(o in os_ for o in owners)]
            for o in owners:
                blob_txt = f"{o.get('plain', '')} {o.get('desc', '')}"
                if not any(kw in blob_txt for kw in ("区分", "不同", "不是", "重号", "别混", "勿混", "两套")):
                    names = " vs ".join(x.get("name", x["id"]) for x in owners)
                    warnings.append(
                        f"enum numeric overlap ({', '.join(shared_vals[:5])}) between {names} — explicitly distinguish in '{o.get('name')}' plain/desc"
                    )
                    break

    # 6. Plaintext secrets & single-line minified JSON blocks
    for group_name, group in (("node", nodes), ("edge", edges), ("concept", concepts)):
        for obj in group:
            code_val = str(obj.get("code", "")).strip()
            if code_val:
                check_secret_leak(f"{group_name} '{obj.get('id')}' code", code_val, errors)
            if code_val and "\n" not in code_val and len(code_val) > 60 and code_val.startswith(("{", "[")):
                warnings.append(f"{group_name} '{obj.get('id')}' has single-line minified JSON in 'code' (render_flow.py will auto-format)")

    concepts_for_id_scan = [
        ({k: v for k, v in c.items() if k not in ("code", "fields")} if c.get("cat") == "entity" else c)
        for c in concepts
    ]
    all_blob = json.dumps({"n": nodes, "e": edges, "c": concepts_for_id_scan}, ensure_ascii=False).replace("\\n", " ").replace("\\t", " ")
    alias_blob = " ".join(f"{c.get('name','')} {c.get('alias','')}" for c in concepts).lower()
    known_ids = set(node_ids) | set(edge_ids) | set(concept_ids)
    unregistered_ids = [
        tok for tok in sorted(set(re.findall(r"\b[a-z][a-z0-9_]*_id\b", all_blob)))
        if tok not in alias_blob and tok not in known_ids and tok not in ("type_id", "item_id")
    ]
    if unregistered_ids:
        warnings.append(f"unregistered *_id tokens found in code/text (consider adding to concepts): {', '.join(unregistered_ids[:12])}")

    return {
        "valid": not errors,
        "mode": mode,
        "errors": errors,
        "warnings": warnings,
        "counts": {
            "lanes": len(lanes),
            "services": len(services),
            "nodes": len(nodes),
            "edges": len(edges),
            "concepts": len(concepts),
            "configs": len(configs),
            "logic_tabs": len(logic_explainers) if isinstance(logic_explainers, list) else 0,
        },
    }


def validate(spec_path: Path, json_output: bool = False, allow_concept_config_ref: bool = False) -> int:
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as ex:
        if json_output:
            print(json.dumps({"valid": False, "errors": [f"invalid JSON: {ex}"], "warnings": []}, ensure_ascii=False, indent=2))
        else:
            print(f"ERROR: invalid JSON: {ex}", file=sys.stderr)
        return 1

    res = validate_spec(spec, allow_concept_config_ref=allow_concept_config_ref)
    if json_output:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["valid"] else 1

    for w in res["warnings"]:
        print(f"WARN:  {w}")
    for err in res["errors"]:
        print(f"ERROR: {err}", file=sys.stderr)

    if not res["valid"]:
        print(f"Validation FAILED: {len(res['errors'])} error(s), {len(res['warnings'])} warning(s)", file=sys.stderr)
        return 1
    c = res["counts"]
    print(
        f"Validation PASSED: {c['lanes']} lanes, {c['services']} services, "
        f"{c['nodes']} nodes, {c['edges']} edges, {c['concepts']} concepts, "
        f"{c['configs']} configs, {c['logic_tabs']} logic tabs ({len(res['warnings'])} warning(s)) [mode={res['mode']}]"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate a flow-spec.json before rendering to HTML")
    ap.add_argument("spec", type=Path)
    ap.add_argument("--json", action="store_true", help="Emit validation report as JSON")
    ap.add_argument(
        "--allow-concept-config-ref",
        action="store_true",
        help="Allow flow[].uses[kind=config].ref to reference a concept id instead of a top-level configs{} key",
    )
    args = ap.parse_args()
    return validate(args.spec, json_output=args.json, allow_concept_config_ref=args.allow_concept_config_ref)


if __name__ == "__main__":
    sys.exit(main())
