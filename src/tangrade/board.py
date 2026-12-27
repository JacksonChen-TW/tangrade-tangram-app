"""Board state and snapping."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .generator import Puzzle
from .geometry import intersection_area, point_in_polygon
from .pieces import ALL_PIECES, PieceKind, Placement
from .scalar import Vec2


@dataclass
class BoardState:
    """Current placement of each piece (absent = not yet placed)."""

    placements: dict[PieceKind, Placement] = field(default_factory=dict)

    def place(self, placement: Placement) -> None:
        self.placements[placement.kind] = placement

    def remove(self, kind: PieceKind) -> None:
        self.placements.pop(kind, None)

    def clear(self) -> None:
        self.placements.clear()

    @property
    def is_complete(self) -> bool:
        return len(self.placements) == len(ALL_PIECES)

    def has_overlap(self) -> bool:
        polys = [p.float_polygon() for p in self.placements.values()]
        for i, a in enumerate(polys):
            for b in polys[i + 1:]:
                if intersection_area(a, b) > 1e-6:
                    return True
        return False

    def is_solved(self, puzzle: Puzzle) -> bool:
        """All pieces placed, no overlap, everything inside the outline.

        Total piece area equals the outline area (32), so containment plus
        no-overlap implies an exact tiling.
        """
        if not self.is_complete or self.has_overlap():
            return False
        loops = [[p.as_float() for p in loop] for loop in puzzle.outline]
        for placement in self.placements.values():
            for vertex in placement.float_polygon():
                if not any(point_in_polygon(vertex, loop) for loop in loops):
                    return False
            if not any(point_in_polygon(placement.centroid(), loop)
                       for loop in loops):
                return False
        return True


class SnapSolver:
    """Snap a dragged piece to nearby solution placements / grid angles."""

    def __init__(self, position_threshold: float = 0.75):
        self.position_threshold = position_threshold

    @staticmethod
    def snap_rotation(degrees: float) -> int:
        """Nearest 45-degree step for a free rotation angle."""
        return round(degrees / 45.0) % 8

    def snap(self, candidate: Placement,
             targets) -> Placement:
        """Return the target placement if ``candidate`` is close to one
        of the same kind (position within threshold, same rotation/flip),
        otherwise return ``candidate`` unchanged."""
        cx, cy = candidate.position.as_float()
        best = None
        best_distance = self.position_threshold
        for target in targets:
            if target.kind is not candidate.kind:
                continue
            if target.rotation_steps % 8 != candidate.rotation_steps % 8:
                continue
            if target.flipped != candidate.flipped:
                continue
            tx, ty = target.position.as_float()
            distance = math.hypot(cx - tx, cy - ty)
            if distance <= best_distance:
                best, best_distance = target, distance
        return best if best is not None else candidate
