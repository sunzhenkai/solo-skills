#!/usr/bin/env python3
"""Shared pure-stdlib geometry helpers for Flow Atlas layout, validation, and rendering."""
from __future__ import annotations

import math

SVC_PAD_X = 20
SVC_PAD_TOP = 36
SVC_PAD_BOT = 18
SVC_BADGE_PROTRUSION = 11
LANE_HEADER_CLEARANCE = 68


def est_text_width(text, font_size):
    """Estimate rendered pixel width with distinct CJK full-width vs ASCII advance."""
    total = 0.0
    for ch in str(text or ""):
        code = ord(ch)
        if code > 0x2E7F or ch in "→←↔×·—–…":
            total += font_size * 1.02
        elif ch.isupper():
            total += font_size * 0.64
        elif ch in " iltfrjI1.,:;|!":
            total += font_size * 0.36
        else:
            total += font_size * 0.56
    return total


def rects_overlap(a, b, tol=2):
    return not (
        a[0] + a[2] <= b[0] + tol
        or b[0] + b[2] <= a[0] + tol
        or a[1] + a[3] <= b[1] + tol
        or b[1] + b[3] <= a[1] + tol
    )


def rect_gap(a, b):
    """Minimum axis-aligned gap between two non-overlapping rects (0 if touching/overlapping)."""
    dx = max(0, max(a[0] - (b[0] + b[2]), b[0] - (a[0] + a[2])))
    dy = max(0, max(a[1] - (b[1] + b[3]), b[1] - (a[1] + a[3])))
    return math.hypot(dx, dy)


def rect_contains(outer, inner):
    return (
        inner[0] >= outer[0]
        and inner[1] >= outer[1]
        and inner[0] + inner[2] <= outer[0] + outer[2]
        and inner[1] + inner[3] <= outer[1] + outer[3]
    )


def seg_crosses_rect(p1, p2, rect, inset=3):
    """Detect axis-aligned or diagonal segment intersecting a rect interior."""
    rx, ry, rw, rh = rect
    x_min, x_max = rx + inset, rx + rw - inset
    y_min, y_max = ry + inset, ry + rh - inset
    if x_min >= x_max or y_min >= y_max:
        return False

    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - x_min), (dx, x_max - x1), (-dy, y1 - y_min), (dy, y_max - y1)):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    return False
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return False
                if t < t1:
                    t1 = t
    return t0 < t1


def compute_service_box(svc, nodes_by_id):
    """Use explicit x/y/w/h if provided; otherwise compute padded envelope around member nodes."""
    if all(k in svc for k in ("x", "y", "w", "h")):
        return svc["x"], svc["y"], svc["w"], svc["h"]
    members = [nodes_by_id[nid] for nid in svc.get("nodes", []) if nid in nodes_by_id]
    if not members:
        return 0, 0, 100, 80
    min_x = min(n["x"] for n in members) - SVC_PAD_X
    min_y = min(n["y"] for n in members) - SVC_PAD_TOP
    max_x = max(n["x"] + n["w"] for n in members) + SVC_PAD_X
    max_y = max(n["y"] + n["h"] for n in members) + SVC_PAD_BOT
    return min_x, min_y, max_x - min_x, max_y - min_y


STAGE_DETAIL_FIELDS = (
    "plain", "inputs", "outputs", "flow", "pseudocode", "details", "source", "stageCode", "subtitle"
)


def has_lane_detail(lane):
    """Return True when a lane declares optional stage-detail card/modal fields."""
    if not isinstance(lane, dict):
        return False
    for k in STAGE_DETAIL_FIELDS:
        val = lane.get(k)
        if isinstance(val, str) and val.strip():
            return True
        if isinstance(val, list) and len(val) > 0:
            return True
    return False


def lane_badge_rect(lane):
    extra = 24 if has_lane_detail(lane) else 0
    lbw = max(96, int(est_text_width(lane.get("label", ""), 12) + 30 + extra))
    return (lane["x"] + 20, lane["y"] + 16, lbw, 26)


def service_badge_layout(svc, box):
    """Return ((bx, by, bw, bh), font_size) for a service box's floating top badge."""
    sx, sy, sw, _sh = box
    svc_name = svc.get("name", "")
    svc_font = 10.5
    need_bw = int(est_text_width(svc_name, svc_font) + 22)
    if need_bw > sw - 12:
        svc_font = 9.5
        need_bw = int(est_text_width(svc_name, svc_font) + 18)
    bw = min(max(40, sw - 8), max(96, need_bw))
    return (sx + 8, sy - SVC_BADGE_PROTRUSION, bw, 21), svc_font


def service_badge_rect(svc, box):
    rect, _font = service_badge_layout(svc, box)
    return rect


def spine_capsule_rect(sp, idx, lanes_by_id):
    lane_ref = lanes_by_id.get(sp.get("lane", ""))
    sx = sp.get("x", lane_ref["x"] if lane_ref else 24 + idx * 320)
    sy = sp.get("y", 16)
    sw = sp.get("w", lane_ref["w"] if lane_ref else 300)
    sh = sp.get("h", 48)
    return (sx, sy, sw, sh)


def auto_edge_points(src, dst):
    """Compute clean orthogonal elbow points between two node rects."""
    sx, sy, sw, sh = src["x"], src["y"], src["w"], src["h"]
    dx, dy, dw, dh = dst["x"], dst["y"], dst["w"], dst["h"]
    scx, scy = sx + sw / 2, sy + sh / 2
    dcx, dcy = dx + dw / 2, dy + dh / 2

    if dx >= sx + sw - 4:  # left -> right
        p0 = [sx + sw, scy]
        p3 = [dx, dcy]
        if abs(scy - dcy) < 4:
            return [p0, p3]
        mx = (p0[0] + p3[0]) / 2
        return [p0, [mx, p0[1]], [mx, p3[1]], p3]
    if sx >= dx + dw - 4:  # right -> left
        p0 = [sx, scy]
        p3 = [dx + dw, dcy]
        if abs(scy - dcy) < 4:
            return [p0, p3]
        mx = (p0[0] + p3[0]) / 2
        return [p0, [mx, p0[1]], [mx, p3[1]], p3]
    if dy >= sy + sh - 4:  # top -> bottom
        p0 = [scx, sy + sh]
        p3 = [dcx, dy]
        if abs(scx - dcx) < 4:
            return [p0, p3]
        my = (p0[1] + p3[1]) / 2
        return [p0, [p0[0], my], [p3[0], my], p3]
    # bottom -> top
    p0 = [scx, sy]
    p3 = [dcx, dy + dh]
    if abs(scx - dcx) < 4:
        return [p0, p3]
    my = (p0[1] + p3[1]) / 2
    return [p0, [p0[0], my], [p3[0], my], p3]


def longest_segment(pts):
    """Return (p0, p1, seg_len) for the longest straight segment in a polyline."""
    if not pts:
        return ([0, 0], [0, 0], 0.0)
    if len(pts) == 1:
        return (pts[0], pts[0], 0.0)
    best_p0, best_p1, best_len = pts[0], pts[1], -1.0
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if seg_len > best_len:
            best_len = seg_len
            best_p0, best_p1 = p0, p1
    return (best_p0, best_p1, max(0.0, best_len))


def best_label_pos(pts):
    """Pick the midpoint of the longest straight segment so labels never sit on elbow corners."""
    p0, p1, _ = longest_segment(pts)
    return [(p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0]


def edge_label_rect(label, pos):
    lw = max(56, int(est_text_width(label, 10.5) + 18))
    return (pos[0] - lw / 2.0, pos[1] - 10.0, lw, 20.0)


def point_segment_distance(pt, p0, p1):
    """Euclidean distance from point pt=(x,y) to line segment p0->p1."""
    px, py = pt
    x1, y1 = p0
    x2, y2 = p1
    dx, dy = x2 - x1, y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / len_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def host_segment_for_label(pts, pos):
    """Find the polyline segment closest to pos and return (p0, p1, seg_len, is_horizontal)."""
    if not pts or len(pts) < 2:
        return ([0, 0], [0, 0], 0.0, True)
    best = None
    best_dist = float("inf")
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        d = point_segment_distance(pos, p0, p1)
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if d < best_dist or (abs(d - best_dist) < 1e-6 and best is not None and seg_len > best[2]):
            best_dist = d
            is_h = abs(p1[1] - p0[1]) <= abs(p1[0] - p0[0])
            best = (p0, p1, seg_len, is_h)
    return best
