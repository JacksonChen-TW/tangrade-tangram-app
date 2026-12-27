"""Puzzle generation: random tiling + boundary tracing.

Pieces are placed one by one, edge/vertex-adjacent to the pieces already
down and never overlapping. The outline is then traced from the placed
pieces, so the placement that produced the outline is always a valid
solution -- every generated puzzle is solvable by construction.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .geometry import intersection_area, shared_boundary_length
from .pieces import ALL_PIECES, PieceKind, Placement, polygon_area
from .scalar import Vec2


@dataclass(frozen=True)
class Puzzle:
    solution: tuple[Placement, ...]
    outline: tuple[tuple[Vec2, ...], ...]  # one or more closed loops

    @property
    def outline_area(self) -> float:
        return sum(abs(polygon_area(loop)) for loop in self.outline)


class BoundaryTracer:
    """Trace the union outline of placed pieces.

    Directed edges that appear in both directions are interior (shared by
    two pieces) and cancel out; the remaining edges chain into loops.
    Vertex identity uses exact ``Vec2`` equality, so no epsilon matching
    is needed.
    """

    @staticmethod
    def trace(placements) -> tuple[tuple[Vec2, ...], ...]:
        edges: dict[tuple[Vec2, Vec2], int] = {}
        for placement in placements:
            polygon = placement.polygon()
            if polygon_area(polygon) < 0:
                polygon = tuple(reversed(polygon))
            for a, b in zip(polygon, polygon[1:] + polygon[:1]):
                if (b, a) in edges:
                    del edges[(b, a)]
                else:
                    edges[(a, b)] = edges.get((a, b), 0) + 1

        outgoing: dict[Vec2, list[Vec2]] = {}
        for (a, b), count in edges.items():
            outgoing.setdefault(a, []).extend([b] * count)

        loops = []
        while outgoing:
            start = next(iter(outgoing))
            loop = [start]
            current = start
            while True:
                targets = outgoing.get(current)
                if not targets:
                    break
                nxt = targets.pop()
                if not targets:
                    del outgoing[current]
                if nxt == start:
                    break
                loop.append(nxt)
                current = nxt
            if len(loop) >= 3:
                loops.append(tuple(loop))
        return tuple(loops)


class PuzzleGenerator:
    """Randomly tile the seven pieces into a connected silhouette."""

    def __init__(self, rng: random.Random | None = None, max_attempts: int = 4000):
        self.rng = rng or random.Random()
        self.max_attempts = max_attempts

    def generate(self) -> Puzzle:
        for _restart in range(50):
            placements = self._try_generate()
            if placements is not None:
                outline = BoundaryTracer.trace(placements)
                # Reject pinched silhouettes that split into several loops.
                if len(outline) == 1:
                    return Puzzle(tuple(placements), outline)
        raise RuntimeError("could not generate a puzzle")

    def _try_generate(self) -> list[Placement] | None:
        kinds = list(ALL_PIECES)
        self.rng.shuffle(kinds)
        placed: list[Placement] = [
            Placement(kinds[0], Vec2(0, 0), self.rng.randrange(8),
                      flipped=(kinds[0] is PieceKind.PARALLELOGRAM
                             and self.rng.random() < 0.5))
        ]
        for kind in kinds[1:]:
            candidate = self._place_next(kind, placed)
            if candidate is None:
                return None
            placed.append(candidate)
        return placed

    def _place_next(self, kind: PieceKind,
                    placed: list[Placement]) -> Placement | None:
        placed_polys = [p.float_polygon() for p in placed]
        anchors = [vertex for p in placed for vertex in p.polygon()]
        for _ in range(self.max_attempts):
            rotation = self.rng.randrange(8)
            flipped = kind is PieceKind.PARALLELOGRAM and self.rng.random() < 0.5
            probe = Placement(kind, Vec2(0, 0), rotation, flipped)
            # Align one of the new piece's vertices with an existing vertex.
            anchor = self.rng.choice(anchors)
            own_vertex = self.rng.choice(probe.polygon())
            candidate = Placement(kind, anchor - own_vertex, rotation, flipped)
            poly = candidate.float_polygon()
            if any(intersection_area(poly, other) > 1e-6
                   for other in placed_polys):
                continue
            # Require a shared edge segment (not just a touching vertex)
            # so the silhouette stays one connected region.
            if not any(shared_boundary_length(poly, other) > 0.1
                       for other in placed_polys):
                continue
            return candidate
        return None


class TargetedPuzzleGenerator:
    """Generate puzzles whose difficulty lands near a target rating.

    Candidates are sampled until one falls within ``target ± tolerance``
    (default 50); if none does within ``max_candidates`` tries, the
    closest candidate is returned.
    """

    def __init__(self, generator: PuzzleGenerator | None = None,
                 evaluator=None, tolerance: float = 50.0,
                 max_candidates: int = 60):
        from .difficulty import DifficultyEvaluator

        self.generator = generator or PuzzleGenerator()
        self.evaluator = evaluator or DifficultyEvaluator()
        self.tolerance = tolerance
        self.max_candidates = max_candidates

    def generate(self, target_difficulty: float) -> tuple[Puzzle, float]:
        best: tuple[Puzzle, float] | None = None
        for _ in range(self.max_candidates):
            puzzle = self.generator.generate()
            difficulty = self.evaluator.evaluate(puzzle)
            if best is None or abs(difficulty - target_difficulty) < \
                    abs(best[1] - target_difficulty):
                best = (puzzle, difficulty)
            if abs(difficulty - target_difficulty) <= self.tolerance:
                return puzzle, difficulty
        assert best is not None
        return best
