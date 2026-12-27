"""Demo: generate a targeted puzzle, solve it, update the rating."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from tangrade import (DifficultyEvaluator, LevelSession, PuzzleGenerator,
                      SkillRatingTracker, TargetedPuzzleGenerator)


def main() -> None:
    rng = random.Random(42)
    tracker = SkillRatingTracker(rating=1200.0)
    targeted = TargetedPuzzleGenerator(
        generator=PuzzleGenerator(rng=rng),
        evaluator=DifficultyEvaluator(),
    )
    session = LevelSession.new_level(tracker, targeted)
    puzzle = session.puzzle

    print(f"Player rating      : {tracker.rating:.1f}")
    print(f"Puzzle difficulty  : {session.difficulty:.1f} "
          f"(target {tracker.rating:.0f} ± 50)")
    print(f"Outline loops      : {len(puzzle.outline)}")
    print(f"Outline area       : {puzzle.outline_area:.6f} (expected 32)")
    print("Solution placements:")
    for placement in puzzle.solution:
        x, y = placement.position.as_float()
        print(f"  {placement.kind.value:18s} pos=({x:+.3f}, {y:+.3f}) "
              f"rot={placement.rotation_steps * 45:3d}° "
              f"flipped={placement.flipped} area={placement.area():.1f}")

    # Play the solution back onto the board.
    for placement in puzzle.solution:
        session.place(placement)
    print(f"Board solved       : {session.is_solved}")

    session.foreground_time = 75.0
    session.drag_time = 20.0
    session.hints_used = 1
    delta = session.finish(tracker)
    print(f"Rating change      : {delta:+.2f} -> {tracker.rating:.1f}")


if __name__ == "__main__":
    main()
