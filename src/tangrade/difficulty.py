"""Difficulty evaluation from six silhouette features.

Difficulty is reported on the same scale as the player rating:
``difficulty = 1200 + 200 * z`` where ``z`` is a weighted combination of
normalized features. Feature weights are configurable defaults (tune them
against play-test data); they are not hard-coded constants of the design.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .generator import Puzzle
from .pieces import PieceKind, polygon_area

FEATURE_NAMES = (
    "reflex_vertices",      # concave corners of the outline
    "asymmetry",            # 1 - mirror symmetry of the outline
    "contact_edges",        # shared edges between pieces in the solution
    "flipped_parallelogram",  # solution needs the parallelogram flipped
    "elongation",           # bounding-box aspect / compactness
    "boundary_complexity",  # outline vertices relative to a rectangle
)

DEFAULT_WEIGHTS = {
    "reflex_vertices": 0.30,
    "asymmetry": 0.20,
    "contact_edges": 0.15,
    "flipped_parallelogram": 0.10,
    "elongation": 0.15,
    "boundary_complexity": 0.10,
}


@dataclass
class DifficultyEvaluator:
    weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    base: float = 1200.0
    scale: float = 200.0

    def features(self, puzzle: Puzzle) -> dict[str, float]:
        outline = [p.as_float() for loop in puzzle.outline for p in loop]
        main_loop = max(puzzle.outline, key=lambda loop: abs(polygon_area(loop)))
        main_pts = [p.as_float() for p in main_loop]

        reflex = 0
        n = len(main_pts)
        orientation = 1 if polygon_area(main_pts) > 0 else -1
        for i in range(n):
            ax, ay = main_pts[i - 1]
            bx, by = main_pts[i]
            cx, cy = main_pts[(i + 1) % n]
            cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
            if cross * orientation < -1e-9:
                reflex += 1

        xs = [x for x, _ in outline]
        ys = [y for _, y in outline]
        width = max(xs) - min(xs) or 1.0
        height = max(ys) - min(ys) or 1.0
        aspect = max(width, height) / min(width, height)

        # Mirror symmetry: reflect outline vertices across the vertical
        # centre line and count how many land on another vertex.
        centre_x = (max(xs) + min(xs)) / 2.0
        vertex_set = {(round(x, 6), round(y, 6)) for x, y in outline}
        mirrored = sum(
            1 for x, y in outline
            if (round(2 * centre_x - x, 6), round(y, 6)) in vertex_set
        )
        symmetry = mirrored / len(outline) if outline else 0.0

        # Shared edges in the solution: directed edges with a reverse twin.
        directed = []
        for placement in puzzle.solution:
            polygon = placement.polygon()
            directed.extend(zip(polygon, polygon[1:] + polygon[:1]))
        directed_set = set(directed)
        contact = sum(1 for a, b in directed if (b, a) in directed_set) // 2

        flipped = any(p.flipped for p in puzzle.solution
                      if p.kind is PieceKind.PARALLELOGRAM)

        return {
            "reflex_vertices": min(reflex / 8.0, 1.0),
            "asymmetry": 1.0 - symmetry,
            "contact_edges": min(contact / 10.0, 1.0),
            "flipped_parallelogram": 1.0 if flipped else 0.0,
            "elongation": min((aspect - 1.0) / 2.0, 1.0),
            "boundary_complexity": min(max(n - 4, 0) / 16.0, 1.0),
        }

    def z_score(self, puzzle: Puzzle) -> float:
        feats = self.features(puzzle)
        total_weight = sum(self.weights.values()) or 1.0
        weighted = sum(self.weights[name] * feats[name]
                       for name in FEATURE_NAMES) / total_weight
        # Map the 0..1 weighted feature mean onto roughly -2..+2.
        return max(-2.5, min(2.5, (weighted - 0.42) * 6.0))

    def evaluate(self, puzzle: Puzzle) -> float:
        return self.base + self.scale * self.z_score(puzzle)
