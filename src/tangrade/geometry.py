"""Small convex-polygon helpers (every tangram piece is convex)."""
from __future__ import annotations

from .pieces import polygon_area

Point = tuple[float, float]
EPS = 1e-9


def _clip(subject: list[Point], edge_a: Point, edge_b: Point) -> list[Point]:
    """Keep the part of ``subject`` left of edge a->b (CCW clip polygon)."""
    def cross(p: Point) -> float:
        return ((edge_b[0] - edge_a[0]) * (p[1] - edge_a[1])
                - (edge_b[1] - edge_a[1]) * (p[0] - edge_a[0]))

    output: list[Point] = []
    if not subject:
        return output
    prev = subject[-1]
    prev_cross = cross(prev)
    for cur in subject:
        cur_cross = cross(cur)
        if cur_cross >= -EPS:
            if prev_cross < -EPS:
                t = prev_cross / (prev_cross - cur_cross)
                output.append((prev[0] + t * (cur[0] - prev[0]),
                               prev[1] + t * (cur[1] - prev[1])))
            output.append(cur)
        elif prev_cross >= -EPS:
            t = prev_cross / (prev_cross - cur_cross)
            output.append((prev[0] + t * (cur[0] - prev[0]),
                           prev[1] + t * (cur[1] - prev[1])))
        prev, prev_cross = cur, cur_cross
    return output


def intersection_area(a: list[Point], b: list[Point]) -> float:
    """Area of overlap between two convex polygons."""
    if polygon_area(b) < 0:
        b = list(reversed(b))
    clipped = list(a)
    for edge_a, edge_b in zip(b, b[1:] + b[:1]):
        clipped = _clip(clipped, edge_a, edge_b)
        if not clipped:
            return 0.0
    return abs(polygon_area(clipped))


def point_in_polygon(point: Point, polygon: list[Point]) -> bool:
    """Ray casting; points on the boundary count as inside."""
    x, y = point
    inside = False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        # On-segment check.
        cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
        if abs(cross) <= 1e-7 and min(x1, x2) - EPS <= x <= max(x1, x2) + EPS \
                and min(y1, y2) - EPS <= y <= max(y1, y2) + EPS:
            return True
        if (y1 > y) != (y2 > y):
            x_at = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_at:
                inside = not inside
    return inside


def polygons_touch(a: list[Point], b: list[Point]) -> bool:
    """True when the polygons share a vertex or an edge point."""
    for p in a:
        if point_in_polygon(p, b):
            return True
    for p in b:
        if point_in_polygon(p, a):
            return True
    return False


def _segment_overlap_length(a1, a2, b1, b2) -> float:
    """Overlap length of two collinear segments (0 if not collinear)."""
    import math

    dx, dy = a2[0] - a1[0], a2[1] - a1[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return 0.0
    ux, uy = dx / length, dy / length
    # Both b endpoints must lie on line a.
    for px, py in (b1, b2):
        if abs((px - a1[0]) * uy - (py - a1[1]) * ux) > 1e-7:
            return 0.0
    ta = sorted([0.0, length])
    tb = sorted([(b1[0] - a1[0]) * ux + (b1[1] - a1[1]) * uy,
                 (b2[0] - a1[0]) * ux + (b2[1] - a1[1]) * uy])
    return max(0.0, min(ta[1], tb[1]) - max(ta[0], tb[0]))


def shared_boundary_length(a: list[Point], b: list[Point]) -> float:
    total = 0.0
    for a1, a2 in zip(a, a[1:] + a[:1]):
        for b1, b2 in zip(b, b[1:] + b[:1]):
            total += _segment_overlap_length(a1, a2, b1, b2)
    return total
