import math
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tangrade import (TOTAL_AREA, BoardState, DifficultyEvaluator,
                      ExactScalar, LevelSession, PieceKind, Placement,
                      PuzzleGenerator, SkillRatingTracker, SnapSolver,
                      TargetedPuzzleGenerator, Vec2, effective_time,
                      expected_score, score)
from tangrade.geometry import intersection_area
from tangrade.pieces import LOCAL_POLYGONS, polygon_area


class TestExactScalar(unittest.TestCase):
    def test_arithmetic(self):
        a = ExactScalar(1, 1)          # 1 + √2
        b = ExactScalar(1, -1)         # 1 - √2
        self.assertEqual(a * b, ExactScalar(-1))       # 1 - 2
        self.assertEqual(a + b, ExactScalar(2))
        self.assertEqual(a - b, ExactScalar(0, 2))
        self.assertEqual(ExactScalar(0, 1) * ExactScalar(0, 1), ExactScalar(2))
        self.assertEqual(a / a, ExactScalar(1))

    def test_exact_comparison(self):
        # √2 ≈ 1.41421...; comparisons must not rely on floats.
        self.assertGreater(ExactScalar(0, 1), ExactScalar(Fraction(7, 5)))
        self.assertLess(ExactScalar(0, 1), ExactScalar(Fraction(17, 12)))
        self.assertEqual(ExactScalar(3, -2).sign(), 1)   # 3 > 2√2
        self.assertEqual(ExactScalar(2, -2).sign(), -1)  # 2 < 2√2

    def test_rotate45_exact(self):
        v = Vec2(1, 0)
        for _ in range(8):
            v = v.rotate45(1)
        self.assertEqual(v, Vec2(1, 0))  # full turn, no drift
        self.assertEqual(Vec2(1, 1).rotate45(1), Vec2(0, ExactScalar(0, 1)))


class TestPieces(unittest.TestCase):
    def test_total_area_32(self):
        areas = [abs(polygon_area(poly)) for poly in LOCAL_POLYGONS.values()]
        self.assertEqual(len(areas), 7)
        self.assertAlmostEqual(sum(areas), 32.0)
        self.assertAlmostEqual(TOTAL_AREA, 32.0)

    def test_placement_area_preserved(self):
        for kind in PieceKind:
            for steps in range(8):
                p = Placement(kind, Vec2(3, -2), steps, flipped=True)
                self.assertAlmostEqual(
                    p.area(), abs(polygon_area(LOCAL_POLYGONS[kind])))


class TestGenerator(unittest.TestCase):
    def test_generated_puzzle_is_solvable(self):
        rng = random.Random(7)
        generator = PuzzleGenerator(rng=rng)
        for _ in range(10):
            puzzle = generator.generate()
            self.assertEqual(len(puzzle.solution), 7)
            self.assertAlmostEqual(puzzle.outline_area, 32.0, places=6)
            polys = [p.float_polygon() for p in puzzle.solution]
            for i, a in enumerate(polys):
                for b in polys[i + 1:]:
                    self.assertLessEqual(intersection_area(a, b), 1e-6)
            board = BoardState()
            for placement in puzzle.solution:
                board.place(placement)
            self.assertTrue(board.is_solved(puzzle))

    def test_targeted_within_50(self):
        rng = random.Random(11)
        targeted = TargetedPuzzleGenerator(
            generator=PuzzleGenerator(rng=rng), max_candidates=200)
        puzzle, difficulty = targeted.generate(1200.0)
        self.assertLessEqual(abs(difficulty - 1200.0), 50.0)


class TestDifficulty(unittest.TestCase):
    def test_six_features_and_scale(self):
        puzzle = PuzzleGenerator(rng=random.Random(3)).generate()
        evaluator = DifficultyEvaluator()
        feats = evaluator.features(puzzle)
        self.assertEqual(len(feats), 6)
        for value in feats.values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)
        difficulty = evaluator.evaluate(puzzle)
        self.assertAlmostEqual(
            difficulty, 1200.0 + 200.0 * evaluator.z_score(puzzle))
        self.assertGreaterEqual(difficulty, 700.0)
        self.assertLessEqual(difficulty, 1700.0)


class TestElo(unittest.TestCase):
    def test_expected_score(self):
        self.assertAlmostEqual(expected_score(1200, 1200), 0.5)
        self.assertAlmostEqual(expected_score(1600, 1200),
                               1 / (1 + 10 ** -1))
        self.assertLess(expected_score(1200, 1600), 0.5)

    def test_score_formula(self):
        self.assertAlmostEqual(score(0), 1.0)
        self.assertAlmostEqual(score(90), 0.5)
        self.assertEqual(score(10, gave_up=True), 0.0)
        # t = foreground - 0.5*drag + 30*hints
        self.assertAlmostEqual(effective_time(100, drag_time=20, hints=1), 120)
        self.assertAlmostEqual(score(100, drag_time=20, hints=1), 90 / 210)

    def test_rating_update(self):
        tracker = SkillRatingTracker(rating=1200.0, k_factor=32.0)
        delta = tracker.update(difficulty=1200.0, foreground_time=90.0)
        self.assertAlmostEqual(delta, 0.0)  # S = E = 0.5
        delta = tracker.update(difficulty=1200.0, foreground_time=0.0)
        self.assertGreater(delta, 0)
        rating_before = tracker.rating
        delta = tracker.update(difficulty=1200.0, foreground_time=30.0,
                               gave_up=True)
        self.assertLess(delta, 0)
        self.assertAlmostEqual(tracker.rating, rating_before + delta)


class TestBoardAndSession(unittest.TestCase):
    def test_snap(self):
        target = Placement(PieceKind.SQUARE, Vec2(2, 2), 1)
        near = Placement(PieceKind.SQUARE, Vec2(Fraction(23, 10), 2), 1)
        far = Placement(PieceKind.SQUARE, Vec2(9, 9), 1)
        solver = SnapSolver()
        self.assertEqual(solver.snap(near, [target]), target)
        self.assertEqual(solver.snap(far, [target]), far)
        self.assertEqual(SnapSolver.snap_rotation(50), 1)
        self.assertEqual(SnapSolver.snap_rotation(350), 0)

    def test_session_flow(self):
        rng = random.Random(5)
        tracker = SkillRatingTracker(rating=1200.0)
        targeted = TargetedPuzzleGenerator(
            generator=PuzzleGenerator(rng=rng), max_candidates=200)
        session = LevelSession.new_level(tracker, targeted)
        self.assertLessEqual(abs(session.difficulty - 1200.0), 50.0)
        self.assertIsNotNone(session.use_hint())
        for placement in session.puzzle.solution:
            session.place(placement)
        self.assertTrue(session.is_solved)
        session.foreground_time = 60.0
        delta = session.finish(tracker)
        self.assertEqual(tracker.games_played, 1)
        self.assertAlmostEqual(tracker.rating, 1200.0 + delta)
        with self.assertRaises(RuntimeError):
            session.finish(tracker)

    def test_give_up(self):
        tracker = SkillRatingTracker(rating=1200.0)
        puzzle = PuzzleGenerator(rng=random.Random(9)).generate()
        session = LevelSession(puzzle=puzzle, difficulty=1200.0)
        session.foreground_time = 45.0
        delta = session.finish(tracker, gave_up=True)
        self.assertLess(delta, 0)


if __name__ == "__main__":
    unittest.main()
