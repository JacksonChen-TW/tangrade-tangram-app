"""Skill rating (ELO-style) updates.

Formulas:
    expected  E = 1 / (1 + 10 ** ((D - R) / 400))
    score     S = 90 / (90 + t)   for a solve, 0 for giving up
    effective t = foreground_time - 0.5 * drag_time + 30 * hints
    update    ΔR = K * (S - E)

``K`` is configurable (default 32).
"""
from __future__ import annotations

from dataclasses import dataclass


def expected_score(rating: float, difficulty: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((difficulty - rating) / 400.0))


def effective_time(foreground_time: float, drag_time: float = 0.0,
                   hints: int = 0) -> float:
    return max(0.0, foreground_time - 0.5 * drag_time + 30.0 * hints)


def score(foreground_time: float, drag_time: float = 0.0, hints: int = 0,
          gave_up: bool = False) -> float:
    if gave_up:
        return 0.0
    t = effective_time(foreground_time, drag_time, hints)
    return 90.0 / (90.0 + t)


@dataclass
class SkillRatingTracker:
    rating: float = 1200.0
    k_factor: float = 32.0
    games_played: int = 0

    def update(self, difficulty: float, foreground_time: float,
               drag_time: float = 0.0, hints: int = 0,
               gave_up: bool = False) -> float:
        """Apply one result and return the rating change ΔR."""
        expected = expected_score(self.rating, difficulty)
        actual = score(foreground_time, drag_time, hints, gave_up)
        delta = self.k_factor * (actual - expected)
        self.rating += delta
        self.games_played += 1
        return delta
