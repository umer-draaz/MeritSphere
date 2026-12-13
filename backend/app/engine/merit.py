"""Merit calculation: aggregate marks, and solve for the mark that is still unknown.

Rules used everywhere (see the design document):
  * every component weight is a percent and the weights of a formula add up to 100;
  * points = weight x percentage / 100, so the aggregate is on a 0-100 scale;
  * bonus marks are added to the aggregate (each bonus is capped by its own maximum);
  * a mark can be FINAL, EXPECTED or UNKNOWN. Unknown parts must be assumed
    (explicit assumption, or one default value) or the result is INCOMPLETE.
"""
from dataclasses import dataclass, field

from .types import ASSUMED, EXPECTED, FINAL, UNKNOWN, Aggregate, Formula, Line, Mark

PART1, PART2 = "INTERMEDIATE_PART1", "INTERMEDIATE_PART2"


def resolve_mark(source_type: str, marks: dict[str, Mark]) -> Mark:
    """Find the student's mark for a formula component, bridging Intermediate parts."""
    mark = marks.get(source_type)
    if mark is not None and mark.known:
        return mark
    if source_type == "INTERMEDIATE":                      # formula uses one combined mark
        known = [m for m in (marks.get(PART1), marks.get(PART2)) if m is not None and m.known]
        if len(known) == 2:
            status = FINAL if all(m.status == FINAL for m in known) else EXPECTED
            return Mark(sum(m.pct for m in known) / 2, status)
        if len(known) == 1:                                # only one part so far: estimate
            return Mark(known[0].pct, EXPECTED)
    if source_type in (PART1, PART2):                      # formula uses parts, student gave one
        combined = marks.get("INTERMEDIATE")
        if combined is not None and combined.known:
            return combined
    return mark if mark is not None else Mark(None, UNKNOWN)


def default_assumption(marks: dict[str, Mark]) -> float | None:
    """Default for unknown parts: the average of the marks the student already has."""
    values = [m.pct for m in marks.values() if m.known]
    return round(sum(values) / len(values), 2) if values else None


def _bonus_points(formula: Formula, claimed: list[str]) -> float:
    wanted = {c.strip().lower() for c in claimed}
    total = 0.0
    for b in formula.bonuses:
        if b.bonus_type.strip().lower() in wanted:
            total += min(b.marks, b.cap) if b.cap is not None else b.marks
    return total


def compute_aggregate(formula: Formula, marks: dict[str, Mark], claimed_bonuses: list[str] | None = None,
                      assumptions: dict[str, float] | None = None,
                      assume_unknown_pct: float | None = None) -> Aggregate:
    assumptions = {k.upper(): v for k, v in (assumptions or {}).items()}
    lines: list[Line] = []
    missing: list[str] = []
    assumed: list[str] = []
    failed: list[str] = []
    for comp in formula.components:
        mark = resolve_mark(comp.source_type, marks)
        pct, status = mark.pct, mark.status
        if not mark.known:
            if comp.source_type in assumptions:
                pct, status = assumptions[comp.source_type], ASSUMED
            elif assume_unknown_pct is not None:
                pct, status = assume_unknown_pct, ASSUMED
            else:
                pct, status = None, UNKNOWN
                missing.append(comp.source_type)
            if status == ASSUMED:
                assumed.append(comp.source_type)
        points = None if pct is None else comp.weight * pct / 100
        lines.append(Line(comp.source_type, comp.weight, pct, points, status))
        if pct is not None and comp.minimum_pct is not None and pct < comp.minimum_pct:
            failed.append(f"{comp.source_type} is below its minimum of {comp.minimum_pct:g}%")
    if missing:
        return Aggregate(None, None, 0.0, lines, missing, True, failed, assumed)
    base = sum(line.points for line in lines)
    bonus = _bonus_points(formula, claimed_bonuses or [])
    if formula.minimum_overall_pct is not None and base < formula.minimum_overall_pct:
        failed.append(f"Overall result is below the minimum of {formula.minimum_overall_pct:g}%")
    is_estimate = any(line.status != FINAL for line in lines)
    return Aggregate(round(base + bonus, 2), round(base, 2), bonus, lines, [], is_estimate, failed, assumed)


def feasibility(required_pct: float) -> str:
    if required_pct <= 80:
        return "ACHIEVABLE"
    if required_pct <= 90:
        return "CHALLENGING"
    if required_pct <= 100:
        return "VERY_DIFFICULT"
    return "NOT_POSSIBLE"


@dataclass
class Required:
    status: str                       # OK | INCOMPLETE | INVALID
    solve_for: str
    required_pct: float | None = None  # exact value needed to reach the closing merit
    effective_pct: float | None = None  # same, but never below the component minimum or 0
    feasibility: str | None = None
    points_known: float = 0.0
    points_needed: float | None = None
    bonus: float = 0.0
    lines: list[Line] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    assumed: list[str] = field(default_factory=list)
    is_estimate: bool = False
    notes: list[str] = field(default_factory=list)


def solve_required(formula: Formula, marks: dict[str, Mark], closing_merit: float, solve_for: str,
                   claimed_bonuses: list[str] | None = None, assumptions: dict[str, float] | None = None,
                   assume_unknown_pct: float | None = None) -> Required:
    """Percentage needed in `solve_for` so that the aggregate reaches `closing_merit`.

    Required% = (closing merit - points already earned - bonus) / (weight / 100)
    """
    target = next((c for c in formula.components if c.source_type == solve_for), None)
    if target is None:
        return Required("INVALID", solve_for, notes=[f"{solve_for} is not part of this formula"])
    if target.weight <= 0:
        return Required("INVALID", solve_for, notes=["The chosen component has zero weight"])

    others = Formula(formula.model_type, [c for c in formula.components if c is not target],
                     formula.bonuses, None, formula.formula_id)
    agg = compute_aggregate(others, marks, claimed_bonuses, assumptions, assume_unknown_pct)
    if agg.missing:
        return Required("INCOMPLETE", solve_for, lines=agg.lines, missing=agg.missing, is_estimate=True,
                        notes=["Give an assumed percentage for the other unknown parts"])
    points_known = agg.base
    needed = closing_merit - points_known - agg.bonus
    required = needed * 100 / target.weight
    effective = max(required, target.minimum_pct or 0.0, 0.0)
    notes = []
    if required <= 0:
        notes.append("Your known marks already reach the closing merit")
    if target.minimum_pct is not None and required < target.minimum_pct:
        notes.append(f"{solve_for} has a minimum of {target.minimum_pct:g}%, which applies")
    lines = agg.lines + [Line(solve_for, target.weight, None, None, UNKNOWN)]
    return Required("OK", solve_for, round(required, 2), round(effective, 2), feasibility(effective),
                    round(points_known, 2), round(needed, 2), agg.bonus, lines, [], agg.assumed,
                    agg.is_estimate or bool(agg.assumed), notes)
