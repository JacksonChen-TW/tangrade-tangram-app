"""Exact arithmetic for values of the form ``n + m*sqrt(2)``.

Tangram geometry rotated in 45-degree steps only ever produces coordinates
in Q(sqrt(2)), so keeping the rational and irrational parts separate avoids
floating-point drift when comparing vertices and cancelling shared edges.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from functools import total_ordering


def _frac(value) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, float):
        return Fraction(value).limit_denominator(10_000)
    return Fraction(value)


@total_ordering
@dataclass(frozen=True)
class ExactScalar:
    """An exact number ``rational + irrational * sqrt(2)``."""

    rational: Fraction = Fraction(0)
    irrational: Fraction = Fraction(0)

    def __init__(self, rational=0, irrational=0):
        object.__setattr__(self, "rational", _frac(rational))
        object.__setattr__(self, "irrational", _frac(irrational))

    @classmethod
    def sqrt2(cls, coefficient=1) -> "ExactScalar":
        return cls(0, coefficient)

    def __add__(self, other):
        other = _coerce(other)
        return ExactScalar(self.rational + other.rational,
                           self.irrational + other.irrational)

    __radd__ = __add__

    def __neg__(self):
        return ExactScalar(-self.rational, -self.irrational)

    def __sub__(self, other):
        return self + (-_coerce(other))

    def __rsub__(self, other):
        return _coerce(other) - self

    def __mul__(self, other):
        other = _coerce(other)
        # (a + b√2)(c + d√2) = (ac + 2bd) + (ad + bc)√2
        return ExactScalar(
            self.rational * other.rational + 2 * self.irrational * other.irrational,
            self.rational * other.irrational + self.irrational * other.rational,
        )

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = _coerce(other)
        denom = other.rational ** 2 - 2 * other.irrational ** 2
        if denom == 0:
            raise ZeroDivisionError("division by zero ExactScalar")
        num = self * ExactScalar(other.rational, -other.irrational)
        return ExactScalar(num.rational / denom, num.irrational / denom)

    def conjugate(self) -> "ExactScalar":
        return ExactScalar(self.rational, -self.irrational)

    def sign(self) -> int:
        """Exact sign of a + b√2 without floating point."""
        a, b = self.rational, self.irrational
        if b == 0:
            return (a > 0) - (a < 0)
        if a == 0:
            return (b > 0) - (b < 0)
        if (a > 0) == (b > 0):
            return 1 if a > 0 else -1
        # Opposite signs: compare a^2 with 2*b^2.
        diff = a * a - 2 * b * b
        if diff == 0:
            return 0
        dominant_positive = (diff > 0) == (a > 0)
        return 1 if dominant_positive else -1

    def __eq__(self, other):
        if isinstance(other, (int, float, Fraction, ExactScalar)):
            return (self - _coerce(other)).sign() == 0
        return NotImplemented

    def __lt__(self, other):
        return (self - _coerce(other)).sign() < 0

    def __hash__(self):
        return hash((self.rational, self.irrational))

    def __float__(self) -> float:
        return float(self.rational) + float(self.irrational) * math.sqrt(2)

    def __repr__(self) -> str:
        return f"ExactScalar({self.rational}, {self.irrational})"

    def __str__(self) -> str:
        if self.irrational == 0:
            return str(self.rational)
        if self.rational == 0:
            return f"{self.irrational}√2"
        sign = "+" if self.irrational > 0 else "-"
        return f"{self.rational}{sign}{abs(self.irrational)}√2"


def _coerce(value) -> ExactScalar:
    if isinstance(value, ExactScalar):
        return value
    return ExactScalar(value)


@dataclass(frozen=True)
class Vec2:
    x: ExactScalar = ExactScalar()
    y: ExactScalar = ExactScalar()

    def __init__(self, x=0, y=0):
        object.__setattr__(self, "x", _coerce(x))
        object.__setattr__(self, "y", _coerce(y))

    def __add__(self, other: "Vec2") -> "Vec2":
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Vec2") -> "Vec2":
        return Vec2(self.x - other.x, self.y - other.y)

    def __neg__(self) -> "Vec2":
        return Vec2(-self.x, -self.y)

    def scale(self, factor) -> "Vec2":
        return Vec2(self.x * factor, self.y * factor)

    def rotate45(self, steps: int) -> "Vec2":
        """Rotate by ``steps`` * 45 degrees, exactly."""
        steps %= 8
        result = self
        for _ in range(steps):
            # (x, y) -> ((x-y)/√2, (x+y)/√2); 1/√2 = √2/2
            half_sqrt2 = ExactScalar(0, Fraction(1, 2))
            result = Vec2((result.x - result.y) * half_sqrt2,
                          (result.x + result.y) * half_sqrt2)
        return result

    def as_float(self) -> tuple[float, float]:
        return float(self.x), float(self.y)
