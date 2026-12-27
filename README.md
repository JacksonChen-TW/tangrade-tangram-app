# TanGrade — Tangram Puzzle Core

Adaptive tangram puzzle engine: procedurally generated silhouettes with
guaranteed solutions, feature-based difficulty evaluation, and an
ELO-style skill rating that targets each new level at the player's
current ability.

## How it works

- **Exact geometry** — Coordinates live in Q(√2): every value is kept as
  `n + m√2` with rational `n, m`, so 45° rotations, vertex matching and
  edge cancellation are exact, with no floating-point drift.
- **Guaranteed-solvable generation** — The seven pieces (total area 32)
  are tiled one by one, each sharing an edge segment with the pieces
  already placed and never overlapping. `BoundaryTracer` then extracts
  the silhouette outline by cancelling interior edges, so the placement
  that produced the outline is always a valid solution.
- **Difficulty** — Six silhouette features (reflex vertices, asymmetry,
  contact edges, flipped parallelogram, elongation, boundary
  complexity) are combined into `difficulty = 1200 + 200·z`, on the same
  scale as the player rating. Feature weights are configurable defaults
  in `DifficultyEvaluator`, meant to be tuned against play-test data.
- **Targeted levels** — `TargetedPuzzleGenerator` samples candidates
  until one's difficulty falls within ±50 of the target rating (or
  returns the closest candidate found).
- **Skill rating** — ELO-style update:
  `E = 1 / (1 + 10^((D−R)/400))`, score `S = 90 / (90 + t)` for a solve
  (0 when giving up), effective time
  `t = foreground − 0.5·drag + 30·hints`, and `ΔR = K·(S − E)`
  (`K` configurable, default 32).

## Project structure

```
src/tangrade/
  scalar.py      ExactScalar (n + m√2) and Vec2 with exact 45° rotation
  pieces.py      The seven pieces, placements, area bookkeeping (total 32)
  geometry.py    Convex-polygon overlap / containment / shared-edge helpers
  generator.py   PuzzleGenerator, BoundaryTracer, TargetedPuzzleGenerator
  difficulty.py  Six-feature DifficultyEvaluator (1200 + 200·z)
  elo.py         Expected score, effective time, SkillRatingTracker
  board.py       BoardState (overlap / solved checks) and SnapSolver
  session.py     LevelSession: one play-through end to end
main.py          Demo
tests/           Unit tests
```

The layering mirrors the game architecture: pure data and exact
arithmetic at the bottom (`scalar`, `pieces`), core rules in the middle
(`generator`, `difficulty`, `elo`, `board`), and session orchestration
on top (`session`), ready to sit under a game-object / UI layer.

## Run

```bash
python3 main.py                              # demo level
python3 -m unittest discover -s tests -v     # tests
```

No third-party dependencies; Python 3.10+.

## Usage

```python
import sys; sys.path.insert(0, "src")
from tangrade import LevelSession, SkillRatingTracker

tracker = SkillRatingTracker(rating=1200.0)
session = LevelSession.new_level(tracker)   # difficulty ≈ rating ± 50
for placement in session.puzzle.solution:   # (player moves go here)
    session.place(placement)
session.foreground_time = 75.0
delta = session.finish(tracker)
print(f"rating {tracker.rating:.1f} ({delta:+.2f})")
```

## Architecture & difficulty model

![Architecture](images/architecture.svg)

![Difficulty and ELO](images/difficulty-elo.svg)

