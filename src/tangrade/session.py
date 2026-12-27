"""One level play-through: puzzle, board, timing, rating update."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .board import BoardState, SnapSolver
from .difficulty import DifficultyEvaluator
from .elo import SkillRatingTracker
from .generator import Puzzle, TargetedPuzzleGenerator
from .pieces import Placement


@dataclass
class LevelSession:
    puzzle: Puzzle
    difficulty: float
    board: BoardState = field(default_factory=BoardState)
    snap_solver: SnapSolver = field(default_factory=SnapSolver)
    hints_used: int = 0
    drag_time: float = 0.0
    foreground_time: float = 0.0
    finished: bool = False
    _started_at: float | None = field(default=None, repr=False)

    @classmethod
    def new_level(cls, tracker: SkillRatingTracker,
                  targeted: TargetedPuzzleGenerator | None = None
                  ) -> "LevelSession":
        """Start a level targeted at the player's current rating (±50)."""
        targeted = targeted or TargetedPuzzleGenerator()
        puzzle, difficulty = targeted.generate(tracker.rating)
        return cls(puzzle=puzzle, difficulty=difficulty)

    def start_timer(self) -> None:
        self._started_at = time.monotonic()

    def stop_timer(self) -> None:
        if self._started_at is not None:
            self.foreground_time += time.monotonic() - self._started_at
            self._started_at = None

    def place(self, placement: Placement, snap: bool = True) -> Placement:
        if snap:
            placement = self.snap_solver.snap(placement, self.puzzle.solution)
        self.board.place(placement)
        return placement

    def use_hint(self) -> Placement | None:
        """Reveal one not-yet-correct solution placement."""
        self.hints_used += 1
        for target in self.puzzle.solution:
            current = self.board.placements.get(target.kind)
            if current != target:
                return target
        return None

    @property
    def is_solved(self) -> bool:
        return self.board.is_solved(self.puzzle)

    def finish(self, tracker: SkillRatingTracker,
               gave_up: bool = False) -> float:
        """End the level, update the rating, return ΔR."""
        if self.finished:
            raise RuntimeError("level already finished")
        self.stop_timer()
        if not gave_up and not self.is_solved:
            raise RuntimeError("board is not solved; pass gave_up=True to quit")
        self.finished = True
        return tracker.update(
            difficulty=self.difficulty,
            foreground_time=self.foreground_time,
            drag_time=self.drag_time,
            hints=self.hints_used,
            gave_up=gave_up,
        )
