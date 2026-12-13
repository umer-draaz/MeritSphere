"""Chance of admission from the history of closing merits.

One definition used everywhere:
  baseline  = weighted average of the last 3 closing merits (newest counts 3, then 2, then 1)
  tolerance = max(3 points, standard deviation of the last 5 closing merits)
  gap       = student's aggregate - baseline

  HIGH      gap >= tolerance
  MEDIUM    gap >= -tolerance
  LOW       gap >= -tolerance x 8/3        (with the default tolerance of 3 this is 8 points)
  VERY_LOW  anything lower
With no history there is no chance level: INSUFFICIENT_DATA (never invented).
"""
import statistics
from dataclasses import dataclass, field

TOLERANCE_FLOOR = 3.0


def _recent(history: list[tuple[int, float]], n: int) -> list[tuple[int, float]]:
    return sorted(history, key=lambda h: h[0], reverse=True)[:n]


def baseline(history: list[tuple[int, float]]) -> float | None:
    recent = _recent(history, 3)
    if not recent:
        return None
    weights = [3, 2, 1][: len(recent)]
    return sum(w * v for w, (_, v) in zip(weights, recent)) / sum(weights)


def tolerance(history: list[tuple[int, float]]) -> float:
    values = [v for _, v in _recent(history, 5)]
    spread = statistics.pstdev(values) if len(values) > 1 else 0.0
    return max(TOLERANCE_FLOOR, spread)


def level_for_gap(gap: float, tol: float) -> str:
    if gap >= tol:
        return "HIGH"
    if gap >= -tol:
        return "MEDIUM"
    if gap >= -tol * 8 / 3:
        return "LOW"
    return "VERY_LOW"


def scenario_values(history: list[tuple[int, float]]) -> dict[str, float]:
    """Closing merits for the optimistic / expected / pessimistic scenarios."""
    values = [v for _, v in _recent(history, 5)]
    return {"optimistic": min(values), "expected": baseline(history), "pessimistic": max(values)}


@dataclass
class Chance:
    level: str
    gap: float | None = None
    baseline: float | None = None
    tolerance: float | None = None
    years_used: list[int] = field(default_factory=list)
    scenarios: dict = field(default_factory=dict)


def assess(total: float | None, history: list[tuple[int, float]]) -> Chance:
    if total is None or not history:
        return Chance("INSUFFICIENT_DATA")
    base, tol = baseline(history), tolerance(history)
    scenarios = {}
    for name, closing in scenario_values(history).items():
        scenarios[name] = {"closing_merit": round(closing, 2), "gap": round(total - closing, 2),
                           "level": level_for_gap(total - closing, tol)}
    return Chance(level_for_gap(total - base, tol), round(total - base, 2), round(base, 2), round(tol, 2),
                  [y for y, _ in _recent(history, 3)], scenarios)
