#!/usr/bin/env python3
"""
Deterministic automatic layout and obstacle-avoiding orthogonal edge routing for Flow Atlas.

Allows agents to author logical flow-spec.json files (lane / col / tier / order / parent)
without hand-calculating pixel coordinates, polyline points, or label positions.
Existing explicit coordinates are preserved by default unless --force is specified.

Pure Python 3 standard library.

Usage:
  python3 layout_flow.py <spec.json> [-o <out.json> | --in-place] [--force]
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _geom import (  # noqa: E402
    LANE_HEADER_CLEARANCE,
    SVC_BADGE_PROTRUSION,
    SVC_PAD_BOT,
    SVC_PAD_TOP,
    SVC_PAD_X,
    auto_edge_points,
    best_label_pos,
    compute_service_box,
    edge_label_rect,
    est_text_width,
    host_segment_for_label,
    lane_badge_rect,
    rect_gap,
    rects_overlap,
    seg_crosses_rect,
    service_badge_rect,
    spine_capsule_rect,
)

TIER_ORDER = {"config": 0, "main": 1, "aux": 2}
SAME_SVC_VGAP = 42
DIFF_SVC_VGAP = 104
COL_GAP = 116
LANE_GAP = 36
LANE_PAD_X = 44
LANE_PAD_BOT = 44
CANVAS_MARGIN = 24
TRACK_SPACING = 22


def _infer_tier(node: dict) -> str:
    t = str(node.get("tier", "")).strip().lower()
    if t in TIER_ORDER:
        return t
    if node.get("kind") == "config":
        return "config"
    return "main"


def _estimate_node_size(node: dict) -> tuple[int, int]:
    ent_w = est_text_width(node.get("entity", ""), 12) + 36
    sub_w = (est_text_width(node.get("subtitle", ""), 10) + 44) if node.get("subtitle") else 0
    w = max(172, int(math.ceil(max(ent_w, sub_w) / 4.0) * 4))
    if node.get("milestone") or node.get("kind") == "hub":
        h = 74
    elif node.get("subtitle"):
        h = 68
    else:
        h = 54
    return w, h


def _resolve_lane_id(node: dict, lanes_by_id: dict, lanes_by_label: dict, default_lane_id: str) -> str:
    raw = node.get("lane")
    if raw in lanes_by_id:
        return raw
    if raw in lanes_by_label:
        return lanes_by_label[raw]["id"]
    return default_lane_id


def _assign_lane_columns(lane_nodes: list[dict], edges: list[dict]) -> dict[str, int]:
    """Assign 0-based logical column index per node inside a single lane."""
    ids = {n["id"] for n in lane_nodes}
    decl_idx = {n["id"]: i for i, n in enumerate(lane_nodes)}
    explicit = {}
    for n in lane_nodes:
        if isinstance(n.get("col"), int) and not isinstance(n.get("col"), bool) and n["col"] >= 0:
            explicit[n["id"]] = n["col"]

    # Build intra-lane DAG (break back-edges using declaration order)
    preds: dict[str, list[str]] = {nid: [] for nid in ids}
    succs: dict[str, list[str]] = {nid: [] for nid in ids}
    for e in edges:
        u, v = e.get("from"), e.get("to")
        if u in ids and v in ids and u != v:
            # Skip reverse cycle edges that violate explicit col or declaration order
            if u in explicit and v in explicit and explicit[u] >= explicit[v]:
                continue
            if decl_idx[u] < decl_idx[v] or (u in explicit and v not in explicit):
                succs[u].append(v)
                preds[v].append(u)

    tier_of = {n["id"]: _infer_tier(n) for n in lane_nodes}

    # First pass: topological longest-path for main-tier nodes
    col: dict[str, int] = dict(explicit)
    # Kahn order
    indeg = {nid: len(preds[nid]) for nid in ids}
    queue = sorted([nid for nid, d in indeg.items() if d == 0], key=lambda x: decl_idx[x])
    topo = []
    while queue:
        u = queue.pop(0)
        topo.append(u)
        for v in succs[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
                queue.sort(key=lambda x: decl_idx[x])
    for nid in sorted(ids, key=lambda x: decl_idx[x]):
        if nid not in topo:
            topo.append(nid)

    # Identify config/aux satellite nodes that attach vertically to a single main-tier node
    satellite_anchor: dict[str, str] = {}
    for n in lane_nodes:
        nid = n["id"]
        if nid in explicit:
            continue
        t = tier_of[nid]
        if t == "config":
            # Config feeding a single intra-lane main node sits right above it
            main_targets = [v for v in succs[nid] if tier_of.get(v) == "main"]
            if len(main_targets) == 1 and not preds[nid]:
                satellite_anchor[nid] = main_targets[0]
        elif t == "aux":
            # Aux node connected to a single intra-lane main node sits right below it
            neighbors = [x for x in set(preds[nid] + succs[nid]) if tier_of.get(x) == "main"]
            if len(neighbors) == 1:
                satellite_anchor[nid] = neighbors[0]

    for nid in topo:
        if nid in col or nid in satellite_anchor:
            continue
        parent_cols = [col[p] for p in preds[nid] if p in col and p not in satellite_anchor]
        col[nid] = (max(parent_cols) + 1) if parent_cols else 0

    for nid, anchor in satellite_anchor.items():
        if nid not in col:
            col[nid] = col.get(anchor, 0)

    # Compact column indices if gaps exist only when none were explicit
    if not explicit and col:
        used = sorted(set(col.values()))
        remap = {c: idx for idx, c in enumerate(used)}
        col = {nid: remap[c] for nid, c in col.items()}
    return col


def _path_crosses_any(pts: list[list[float]], obstacles: list[tuple[str, tuple]], ignore_ids: set[str]) -> bool:
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        for oid, rect in obstacles:
            if oid in ignore_ids:
                continue
            if seg_crosses_rect(p0, p1, rect, inset=2):
                return True
    return False


def _route_edges(
    spec: dict,
    nodes_by_id: dict,
    lanes_by_id: dict,
    force: bool,
    corridor_top_y: float,
    corridor_bot_y: float,
) -> tuple[float, float]:
    """Compute obstacle-avoiding orthogonal polylines and collision-free labelPos for edges."""
    edges = spec.get("edges", []) or []
    leaf_nodes = [
        n for n in nodes_by_id.values()
        if not n.get("container") and all(k in n for k in ("x", "y", "w", "h"))
    ]
    obstacles = [(n["id"], (n["x"], n["y"], n["w"], n["h"])) for n in leaf_nodes]

    # Pre-collect vertical channel usage to stagger overlapping middle segments
    used_mid_x: dict[int, int] = {}
    bot_track_idx = 0
    top_track_idx = 0
    max_corridor_y = corridor_bot_y
    min_corridor_y = corridor_top_y

    for e in edges:
        src = nodes_by_id.get(e.get("from"))
        dst = nodes_by_id.get(e.get("to"))
        if not src or not dst:
            continue
        if not all(k in src for k in ("x", "y", "w", "h")) or not all(k in dst for k in ("x", "y", "w", "h")):
            continue
        if e.get("points") and not force:
            continue

        ignore = {src["id"], dst["id"]}
        direct = auto_edge_points(src, dst)

        if not _path_crosses_any(direct, obstacles, ignore):
            # Stagger vertical elbow segment if multiple edges share exact mx
            if len(direct) == 4 and abs(direct[1][0] - direct[2][0]) < 1e-6:
                mx_key = int(round(direct[1][0] / 6.0))
                cnt = used_mid_x.get(mx_key, 0)
                used_mid_x[mx_key] = cnt + 1
                if cnt > 0:
                    shift = ((cnt + 1) // 2) * 14 * (1 if cnt % 2 == 1 else -1)
                    cand = [
                        direct[0],
                        [direct[1][0] + shift, direct[1][1]],
                        [direct[2][0] + shift, direct[2][1]],
                        direct[3],
                    ]
                    if not _path_crosses_any(cand, obstacles, ignore):
                        direct = cand
            e["points"] = [[round(p[0], 1), round(p[1], 1)] for p in direct]
            continue

        # Direct route crosses a node -> route through dedicated bottom (or top) corridor track
        sx, sy, sw, sh = src["x"], src["y"], src["w"], src["h"]
        dx, dy, dw, dh = dst["x"], dst["y"], dst["w"], dst["h"]
        scx, scy = sx + sw / 2.0, sy + sh / 2.0
        dcx, dcy = dx + dw / 2.0, dy + dh / 2.0

        use_top = (_infer_tier(src) == "config" and _infer_tier(dst) == "config")
        if use_top:
            ty = corridor_top_y - top_track_idx * TRACK_SPACING
            top_track_idx += 1
            min_corridor_y = min(min_corridor_y, ty)
            candidates = [
                [[scx, sy], [scx, ty], [dcx, ty], [dcx, dy]],
                [[sx + sw, scy], [sx + sw + 28, scy], [sx + sw + 28, ty], [dx - 28, ty], [dx - 28, dcy], [dx, dcy]],
                [[sx, scy], [sx - 28, scy], [sx - 28, ty], [dx + dw + 28, ty], [dx + dw + 28, dcy], [dx + dw, dcy]],
            ]
        else:
            ty = corridor_bot_y + bot_track_idx * TRACK_SPACING
            bot_track_idx += 1
            max_corridor_y = max(max_corridor_y, ty)
            # Candidate 1: drop from bottom of src to corridor, rise to bottom of dst
            # Candidate 2/3: exit side into adjacent column gap, drop to corridor, enter dst side
            go_right = dcx >= scx
            exit_x = (sx + sw + 26) if go_right else (sx - 26)
            enter_x = (dx - 26) if go_right else (dx + dw + 26)
            p_src_side = [sx + sw, scy] if go_right else [sx, scy]
            p_dst_side = [dx, dcy] if go_right else [dx + dw, dcy]
            candidates = [
                [[scx, sy + sh], [scx, ty], [dcx, ty], [dcx, dy + dh]],
                [p_src_side, [exit_x, scy], [exit_x, ty], [dcx, ty], [dcx, dy + dh]],
                [[scx, sy + sh], [scx, ty], [enter_x, ty], [enter_x, dcy], p_dst_side],
                [p_src_side, [exit_x, scy], [exit_x, ty], [enter_x, ty], [enter_x, dcy], p_dst_side],
            ]

        chosen = candidates[-1]
        for cand in candidates:
            if not _path_crosses_any(cand, obstacles, ignore):
                chosen = cand
                break
        e["points"] = [[round(p[0], 1), round(p[1], 1)] for p in chosen]

    return min_corridor_y, max_corridor_y


def _place_edge_labels(spec: dict, nodes_by_id: dict, lanes_by_id: dict, force: bool) -> None:
    """Find collision-free labelPos for labeled edges."""
    edges = spec.get("edges", []) or []
    services = spec.get("services", []) or []
    lanes = spec.get("lanes", []) or []
    spine_list = spec.get("spine", []) or []

    leaf_rects = [
        (n["x"], n["y"], n["w"], n["h"])
        for n in nodes_by_id.values()
        if not n.get("container") and all(k in n for k in ("x", "y", "w", "h"))
    ]
    badge_rects = [lane_badge_rect(l) for l in lanes if all(k in l for k in ("x", "y", "w", "h"))]
    for s in services:
        members = [nodes_by_id[nid] for nid in s.get("nodes", []) if nid in nodes_by_id and all(k in nodes_by_id[nid] for k in ("x", "y", "w", "h"))]
        if members or all(k in s for k in ("x", "y", "w", "h")):
            box = compute_service_box(s, nodes_by_id)
            badge_rects.append(service_badge_rect(s, box))
    for idx, sp in enumerate(spine_list):
        badge_rects.append(spine_capsule_rect(sp, idx, lanes_by_id))

    placed_labels: list[tuple] = []

    for e in edges:
        lbl = e.get("label")
        if not lbl:
            continue
        src = nodes_by_id.get(e.get("from"))
        dst = nodes_by_id.get(e.get("to"))
        if not src or not dst:
            continue
        pts = e.get("points") or auto_edge_points(src, dst)
        if e.get("labelPos") and not force:
            placed_labels.append(edge_label_rect(lbl, e["labelPos"]))
            continue

        lw = max(56, int(est_text_width(lbl, 10.5) + 18))
        # Rank polyline segments: prefer horizontal segments that fit label width, then longest segments
        segs = []
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            is_h = abs(p1[1] - p0[1]) <= abs(p1[0] - p0[0])
            fits = (not is_h) or (seg_len >= lw + 12)
            segs.append((0 if (is_h and fits) else (1 if fits else 2), -seg_len, p0, p1, is_h))
        segs.sort(key=lambda item: (item[0], item[1]))

        best_pos = best_label_pos(pts)
        found = False
        for _prio, _neg_len, p0, p1, is_h in segs:
            for t in (0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74):
                cx = p0[0] + (p1[0] - p0[0]) * t
                cy = p0[1] + (p1[1] - p0[1]) * t
                offsets = ((0, 0), (0, -14), (0, 14)) if is_h else ((0, 0), (0, -16), (0, 16))
                for ox, oy in offsets:
                    cand = [round(cx + ox, 1), round(cy + oy, 1)]
                    lrect = edge_label_rect(lbl, cand)
                    if any(rects_overlap(lrect, r, tol=0) for r in badge_rects):
                        continue
                    if any(rects_overlap(lrect, r, tol=1) for r in leaf_rects):
                        continue
                    if any(rects_overlap(lrect, r, tol=0) for r in placed_labels):
                        continue
                    # Also ensure horizontal segment clearance if on a horizontal segment
                    _hp0, _hp1, hlen, his_h = host_segment_for_label(pts, cand)
                    if his_h and hlen > 0 and lrect[2] > hlen - 12 and _prio < 2:
                        continue
                    best_pos = cand
                    found = True
                    break
                if found:
                    break
            if found:
                break

        e["labelPos"] = [round(best_pos[0], 1), round(best_pos[1], 1)]
        placed_labels.append(edge_label_rect(lbl, e["labelPos"]))


def layout_spec(spec: dict, force: bool = False) -> dict:
    """Return a deep-copied spec with deterministic pixel layout and collision-free edge routes."""
    out = copy.deepcopy(spec)
    lanes = out.get("lanes", []) or []
    nodes = out.get("nodes", []) or []
    edges = out.get("edges", []) or []
    services = out.get("services", []) or []
    meta = out.setdefault("meta", {})
    meta.setdefault("diagramType", "flow")
    spine_list = out.get("spine", []) or []

    if not lanes or not nodes:
        return out

    if force:
        for l in lanes:
            for k in ("x", "y", "w", "h"):
                l.pop(k, None)
        for n in nodes:
            for k in ("x", "y", "w", "h"):
                n.pop(k, None)
        for s in services:
            for k in ("x", "y", "w", "h"):
                s.pop(k, None)
        for e in edges:
            e.pop("points", None)
            e.pop("labelPos", None)
        for sp in spine_list:
            for k in ("x", "y", "w", "h"):
                sp.pop(k, None)
        meta.pop("width", None)
        meta.pop("height", None)

    lanes_by_id = {l["id"]: l for l in lanes if l.get("id")}
    lanes_by_label = {l["label"]: l for l in lanes if l.get("label")}
    default_lane_id = lanes[0]["id"]
    nodes_by_id = {n["id"]: n for n in nodes if n.get("id")}

    # If everything already has explicit geometry and not force, preserve layout and only fill missing edge routes/labels
    all_lanes_pos = all(all(k in l for k in ("x", "y", "w", "h")) for l in lanes)
    all_nodes_pos = all(all(k in n for k in ("x", "y", "w", "h")) for n in nodes)
    if all_lanes_pos and all_nodes_pos and not force:
        max_y = max(l["y"] + l["h"] for l in lanes)
        min_y = min(l["y"] for l in lanes)
        _route_edges(out, nodes_by_id, lanes_by_id, force=False, corridor_top_y=min_y + 52, corridor_bot_y=max_y - 24)
        _place_edge_labels(out, nodes_by_id, lanes_by_id, force=False)
        return out

    # Map node -> service id
    node_to_svc: dict[str, str] = {}
    svc_by_id: dict[str, dict] = {}
    for s in services:
        sid = s.get("id")
        if sid:
            svc_by_id[sid] = s
            for nid in s.get("nodes", []) or []:
                node_to_svc[nid] = sid

    # Separate leaf nodes vs containers
    leaf_nodes = [n for n in nodes if not n.get("container")]
    container_nodes = [n for n in nodes if n.get("container")]

    # Group leaf nodes by lane
    lane_nodes_map: dict[str, list[dict]] = {l["id"]: [] for l in lanes if l.get("id")}
    for n in leaf_nodes:
        lid = _resolve_lane_id(n, lanes_by_id, lanes_by_label, default_lane_id)
        lane_nodes_map.setdefault(lid, []).append(n)

    # 1. Compute column assignments & natural sizes per lane
    lane_col_map: dict[str, dict[str, int]] = {}
    node_sizes: dict[str, tuple[int, int]] = {}
    for n in leaf_nodes:
        if all(k in n for k in ("w", "h")):
            node_sizes[n["id"]] = (int(n["w"]), int(n["h"]))
        else:
            node_sizes[n["id"]] = _estimate_node_size(n)

    # Ensure single-column service boxes can comfortably fit their service badge text
    for l in lanes:
        lid = l["id"]
        lnodes = lane_nodes_map.get(lid, [])
        cmap = _assign_lane_columns(lnodes, edges)
        lane_col_map[lid] = cmap

    for sid, s in svc_by_id.items():
        members = [n for n in leaf_nodes if n["id"] in (s.get("nodes") or [])]
        if not members:
            continue
        cols_spanned = {
            (_resolve_lane_id(n, lanes_by_id, lanes_by_label, default_lane_id), lane_col_map[_resolve_lane_id(n, lanes_by_id, lanes_by_label, default_lane_id)].get(n["id"], 0))
            for n in members
        }
        if len(cols_spanned) == 1:
            need_badge_w = int(math.ceil((est_text_width(s.get("name", ""), 10.5) + 34 - 2 * SVC_PAD_X) / 4.0) * 4)
            for n in members:
                w, h = node_sizes[n["id"]]
                if w < need_badge_w:
                    node_sizes[n["id"]] = (need_badge_w, h)

    # 2. Compute global vertical tier bands so main-tier nodes align horizontally across all lanes
    # First inspect max heights needed in config, main, aux across every (lane, col)
    lane_y = 84 if spine_list else 24
    # Reserve clear space under lane badge + service top padding/badge
    content_top_y = lane_y + LANE_HEADER_CLEARANCE + SVC_PAD_TOP

    def _group_cell_nodes(cell_nodes: list[dict]) -> list[dict]:
        return sorted(
            cell_nodes,
            key=lambda n: (
                n.get("order", 10_000) if isinstance(n.get("order"), int) else 10_000,
                node_to_svc.get(n["id"], ""),
                nodes.index(n),
            ),
        )

    def _stack_height(stack: list[dict]) -> int:
        if not stack:
            return 0
        total = 0
        for i, n in enumerate(stack):
            total += node_sizes[n["id"]][1]
            if i > 0:
                prev_svc = node_to_svc.get(stack[i - 1]["id"])
                cur_svc = node_to_svc.get(n["id"])
                total += SAME_SVC_VGAP if (prev_svc and prev_svc == cur_svc) else DIFF_SVC_VGAP
        return total

    # Organize nodes into (lane_id, col_idx, tier) buckets
    buckets: dict[tuple[str, int, str], list[dict]] = {}
    lane_col_indices: dict[str, list[int]] = {}
    for l in lanes:
        lid = l["id"]
        lnodes = lane_nodes_map.get(lid, [])
        cmap = lane_col_map[lid]
        c_set = sorted(set(cmap.values())) if cmap else [0]
        lane_col_indices[lid] = c_set
        for n in lnodes:
            c = cmap.get(n["id"], 0)
            t = _infer_tier(n)
            buckets.setdefault((lid, c, t), []).append(n)
    for key in list(buckets.keys()):
        buckets[key] = _group_cell_nodes(buckets[key])

    max_config_h = 0
    config_to_main_gap = SAME_SVC_VGAP
    max_main_h = 0
    max_main_first_h = 0
    main_to_aux_gap = SAME_SVC_VGAP
    for l in lanes:
        lid = l["id"]
        for c in lane_col_indices[lid]:
            cfg_s = buckets.get((lid, c, "config"), [])
            main_s = buckets.get((lid, c, "main"), [])
            aux_s = buckets.get((lid, c, "aux"), [])
            max_config_h = max(max_config_h, _stack_height(cfg_s))
            max_main_h = max(max_main_h, _stack_height(main_s))
            if main_s:
                max_main_first_h = max(max_main_first_h, node_sizes[main_s[0]["id"]][1])
            if cfg_s and main_s:
                if node_to_svc.get(cfg_s[-1]["id"]) != node_to_svc.get(main_s[0]["id"]):
                    config_to_main_gap = DIFF_SVC_VGAP
                else:
                    config_to_main_gap = max(config_to_main_gap, 76)
            if main_s and aux_s:
                if node_to_svc.get(main_s[-1]["id"]) != node_to_svc.get(aux_s[0]["id"]):
                    main_to_aux_gap = DIFF_SVC_VGAP
                else:
                    main_to_aux_gap = max(main_to_aux_gap, 76)

    config_y = content_top_y
    main_y = (config_y + max_config_h + config_to_main_gap) if max_config_h > 0 else content_top_y + 24
    aux_y = main_y + max(max_main_h, 74) + main_to_aux_gap

    # 3. Assign X and Y coordinates lane by lane, column by column
    cur_lane_x = CANVAS_MARGIN
    lane_x_bounds: dict[str, tuple[int, int]] = {}
    for l in lanes:
        lid = l["id"]
        cols = lane_col_indices[lid]
        col_widths: dict[int, int] = {}
        for c in cols:
            col_all = buckets.get((lid, c, "config"), []) + buckets.get((lid, c, "main"), []) + buckets.get((lid, c, "aux"), [])
            cw = max((node_sizes[n["id"]][0] for n in col_all), default=180)
            col_widths[c] = cw

        # Ensure lane is wide enough for its own badge label
        min_lane_w = max(240, int(est_text_width(l.get("label", ""), 12) + 84))

        cur_x = cur_lane_x + LANE_PAD_X
        for idx_c, c in enumerate(cols):
            cw = col_widths[c]
            for tier_name, base_y in (("config", config_y), ("main", main_y), ("aux", aux_y)):
                stack = buckets.get((lid, c, tier_name), [])
                y_cursor = base_y
                if tier_name == "main" and len(stack) == 1 and max_main_first_h > 0:
                    y_cursor = base_y + (max_main_first_h - node_sizes[stack[0]["id"]][1]) // 2
                for i, n in enumerate(stack):
                    nw, nh = node_sizes[n["id"]]
                    if not all(k in n for k in ("x", "y", "w", "h")):
                        # Center narrower node inside its column
                        nx = cur_x + (cw - nw) // 2
                        n["x"] = int(nx)
                        n["y"] = int(y_cursor)
                        n["w"] = int(nw)
                        n["h"] = int(nh)
                    if i + 1 < len(stack):
                        next_n = stack[i + 1]
                        same_svc = bool(node_to_svc.get(n["id"]) and node_to_svc.get(n["id"]) == node_to_svc.get(next_n["id"]))
                        y_cursor += nh + (SAME_SVC_VGAP if same_svc else DIFF_SVC_VGAP)
            cur_x += cw
            if idx_c < len(cols) - 1:
                # Extra gap when adjacent columns belong to different services
                cur_x += COL_GAP

        lane_w = max(min_lane_w, (cur_x + LANE_PAD_X) - cur_lane_x)
        lane_x_bounds[lid] = (cur_lane_x, lane_w)
        cur_lane_x += lane_w + LANE_GAP

    # 4. Resolve any remaining service-box vertical overlaps/tight gaps deterministically
    for _pass in range(6):
        svc_boxes = []
        for s in services:
            members = [nodes_by_id[nid] for nid in s.get("nodes", []) if nid in nodes_by_id and not nodes_by_id[nid].get("container")]
            if not members:
                continue
            sx, sy, sw, sh = compute_service_box(s, nodes_by_id)
            outer = (sx, sy - SVC_BADGE_PROTRUSION, sw, sh + SVC_BADGE_PROTRUSION)
            svc_boxes.append((s, outer, members))
        moved = False
        for i in range(len(svc_boxes)):
            for j in range(i + 1, len(svc_boxes)):
                s_a, oa, ma = svc_boxes[i]
                s_b, ob, mb = svc_boxes[j]
                # Only adjust pairs that share horizontal span
                horiz_overlap = not (oa[0] + oa[2] <= ob[0] + 4 or ob[0] + ob[2] <= oa[0] + 4)
                if not horiz_overlap:
                    continue
                if rects_overlap(oa, ob, tol=0) or rect_gap(oa, ob) < 28:
                    # Push the lower service downward
                    if oa[1] <= ob[1]:
                        dy = int(math.ceil((oa[1] + oa[3] + 28) - ob[1]))
                        if dy > 0:
                            for m in mb:
                                m["y"] += dy
                            moved = True
                    else:
                        dy = int(math.ceil((ob[1] + ob[3] + 28) - oa[1]))
                        if dy > 0:
                            for m in ma:
                                m["y"] += dy
                            moved = True
        if not moved:
            break

    # 5. Compute parent container node envelopes from their children
    children_by_parent: dict[str, list[dict]] = {}
    for n in leaf_nodes:
        pid = n.get("parent")
        if pid and pid in nodes_by_id:
            children_by_parent.setdefault(pid, []).append(n)
    for cn in container_nodes:
        if all(k in cn for k in ("x", "y", "w", "h")) and not force:
            continue
        kids = children_by_parent.get(cn["id"], [])
        if kids:
            min_x = min(k["x"] for k in kids) - 18
            min_y = min(k["y"] for k in kids) - 48
            max_x = max(k["x"] + k["w"] for k in kids) + 18
            max_y = max(k["y"] + k["h"] for k in kids) + 16
            cn["x"] = int(min_x)
            cn["y"] = int(min_y)
            cn["w"] = int(max(max_x - min_x, est_text_width(cn.get("entity", ""), 12.5) + 32))
            cn["h"] = int(max_y - min_y)
        else:
            lid = _resolve_lane_id(cn, lanes_by_id, lanes_by_label, default_lane_id)
            lx, lw = lane_x_bounds.get(lid, (CANVAS_MARGIN, 280))
            cn["x"] = int(lx + 24)
            cn["y"] = int(main_y - 40)
            cn["w"] = int(max(200, lw - 48))
            cn["h"] = 140

    # 6. Compute initial lane geometry & bottom corridor baseline
    max_content_bottom = lane_y + 240
    for n in nodes:
        if all(k in n for k in ("y", "h")):
            max_content_bottom = max(max_content_bottom, n["y"] + n["h"])
    for s in services:
        members = [nodes_by_id[nid] for nid in s.get("nodes", []) if nid in nodes_by_id]
        if members:
            _sx, sy, _sw, sh = compute_service_box(s, nodes_by_id)
            max_content_bottom = max(max_content_bottom, sy + sh)

    corridor_top_y = lane_y + 52
    corridor_bot_y = max_content_bottom + 26

    # Temporarily set lane rects before routing so label placement can check lane badges
    lane_h_init = max(460, int(corridor_bot_y + LANE_PAD_BOT - lane_y))
    for l in lanes:
        lid = l["id"]
        lx, lw = lane_x_bounds[lid]
        l["x"] = int(lx)
        l["y"] = int(lane_y)
        l["w"] = int(lw)
        l["h"] = int(lane_h_init)

    # 7. Route edges with obstacle avoidance & dedicated corridor tracks
    _min_cy, max_cy = _route_edges(
        out, nodes_by_id, lanes_by_id,
        force=True, corridor_top_y=corridor_top_y, corridor_bot_y=corridor_bot_y,
    )

    # Expand lane height to enclose all bottom corridor tracks comfortably
    final_lane_h = max(lane_h_init, int(max_cy + 36 - lane_y))

    # Guard canvas fill ratio <= 27% (validator warns > 30%)
    total_w = max((l["x"] + l["w"] for l in lanes), default=1200) + CANVAS_MARGIN
    leaf_area = sum(n["w"] * n["h"] for n in leaf_nodes if all(k in n for k in ("w", "h")))
    canvas_h = lane_y + final_lane_h + CANVAS_MARGIN
    if total_w > 0 and leaf_area > 0:
        min_canvas_h = int(math.ceil(leaf_area / (0.26 * total_w)))
        if min_canvas_h > canvas_h:
            final_lane_h += (min_canvas_h - canvas_h)
            canvas_h = lane_y + final_lane_h + CANVAS_MARGIN

    for l in lanes:
        l["h"] = int(final_lane_h)

    meta["width"] = int(total_w)
    meta["height"] = int(canvas_h)

    # 8. Place collision-free edge labels
    _place_edge_labels(out, nodes_by_id, lanes_by_id, force=force)

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Deterministic auto-layout & obstacle-avoiding router for flow-spec.json")
    ap.add_argument("spec", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=None, help="Output spec path (prints JSON to stdout if omitted)")
    ap.add_argument("--in-place", action="store_true", help="Overwrite input spec.json in place")
    ap.add_argument("--force", action="store_true", help="Recompute coordinates even if already present")
    args = ap.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    laid_out = layout_spec(spec, force=args.force)
    rendered = json.dumps(laid_out, ensure_ascii=False, indent=2) + "\n"

    if args.in_place:
        args.spec.write_text(rendered, encoding="utf-8")
        print(f"Laid out in place: {args.spec}")
    elif args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Laid out -> {args.output}")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
