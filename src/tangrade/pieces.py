"""The seven tangram pieces and their placements.

Piece areas sum to 32 (large triangles 8+8, medium 4, small 2+2,
square 4, parallelogram 4).
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .scalar import Vec2


class PieceKind(Enum):
    LARGE_TRIANGLE_1 = "large_triangle_1"
    LARGE_TRIANGLE_2 = "large_triangle_2"
    MEDIUM_TRIANGLE = "medium_triangle"
    SMALL_TRIANGLE_1 = "small_triangle_1"
    SMALL_TRIANGLE_2 = "small_triangle_2"
    SQUARE = "square"
    PARALLELOGRAM = "parallelogram"


def _poly(*points) -> tuple[Vec2, ...]:
    return tuple(Vec2(x, y) for x, y in points)


# Local polygons (counter-clockwise), defined around the origin.
LOCAL_POLYGONS: dict[PieceKind, tuple[Vec2, ...]] = {
    PieceKind.LARGE_TRIANGLE_1: _poly((0, 0), (4, 0), (0, 4)),
    PieceKind.LARGE_TRIANGLE_2: _poly((0, 0), (4, 0), (0, 4)),
    PieceKind.MEDIUM_TRIANGLE: _poly((0, 0), (4, 0), (2, 2)),
    PieceKind.SMALL_TRIANGLE_1: _poly((0, 0), (2, 0), (0, 2)),
    PieceKind.SMALL_TRIANGLE_2: _poly((0, 0), (2, 0), (0, 2)),
    PieceKind.SQUARE: _poly((0, 0), (2, 0), (2, 2), (0, 2)),
    PieceKind.PARALLELOGRAM: _poly((0, 0), (2, 0), (4, 2), (2, 2)),
}

TOTAL_AREA = 32.0


def polygon_area(points) -> float:
    """Signed shoelace area of a float polygon."""
    pts = [p.as_float() if isinstance(p, Vec2) else p for p in points]
    total = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        total += x1 * y2 - x2 * y1
    return total / 2.0


@dataclass(frozen=True)
class Placement:
    """A piece placed on the board.

    ``rotation_steps`` counts 45-degree steps; ``flipped`` mirrors the
    piece across the local Y axis (only the parallelogram needs it).
    """

    kind: PieceKind
    position: Vec2 = Vec2()
    rotation_steps: int = 0
    flipped: bool = False

    def polygon(self) -> tuple[Vec2, ...]:
        points = []
        for point in LOCAL_POLYGONS[self.kind]:
            p = Vec2(-point.x, point.y) if self.flipped else point
            points.append(p.rotate45(self.rotation_steps) + self.position)
        return tuple(points)

    def float_polygon(self) -> list[tuple[float, float]]:
        return [p.as_float() for p in self.polygon()]

    def area(self) -> float:
        return abs(polygon_area(self.polygon()))

    def centroid(self) -> tuple[float, float]:
        pts = self.float_polygon()
        return (sum(x for x, _ in pts) / len(pts),
                sum(y for _, y in pts) / len(pts))


ALL_PIECES = tuple(PieceKind)
