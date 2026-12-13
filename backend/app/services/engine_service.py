"""Connects the database (bundles) to the pure calculation engine.

Rule for unknown marks, used by every endpoint:
  1. a value in `assumptions` (per component) wins;
  2. otherwise `assume_unknown_pct`, if given;
  3. otherwise the average of the marks the student already entered;
  4. with no marks at all the answer is INCOMPLETE.
Any result that uses an assumption or an Expected mark is labelled an estimate.
"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.engine.chance import assess, scenario_values
from app.engine.eligibility import NOT_ELIGIBLE, Eligibility, check_eligibility
from app.engine.merit import compute_aggregate, default_assumption, feasibility, resolve_mark, solve_required
from app.engine.types import UNKNOWN, Mark
from app.schemas.engine import (CalcBase, ChanceIn, EligibleProgramsIn, RecommendIn, RequiredMarksIn, StudentIn)
from app.services.bundles import Bundle, load_bundles, offering_summary

DISCLAIMER = "Results are estimates based on past merit lists. They are not official admission decisions."
GROUPS = {"HIGH": "SAFE", "MEDIUM": "TARGET", "LOW": "REACH"}


def student_marks(student: StudentIn) -> tuple[dict[str, Mark], bool]:
    marks: dict[str, Mark] = {}
    for key, m in student.marks.items():
        pct = m.to_pct()
        marks[key] = Mark(pct, m.status if pct is not None else UNKNOWN)
    return marks, "TEST" in marks and marks["TEST"].known


def _elig(b: Bundle, student: StudentIn, marks, has_test, failed=None) -> Eligibility:
    return check_eligibility(b.rules, b.tests, student.level, student.group, marks, has_test, failed)


def _elig_dict(e: Eligibility) -> dict:
    return {"status": e.status, "reasons": e.reasons, "conditions": e.conditions}


def _assumption(p: CalcBase, marks) -> float | None:
    return p.assume_unknown_pct if p.assume_unknown_pct is not None else default_assumption(marks)


def _one(db: Session, offering_id: int, cycle_id: int | None, seat_type: str) -> Bundle:
    found = load_bundles(db, offering_ids=[offering_id], cycle_id=cycle_id, seat_type=seat_type, active_only=False)
    if not found:
        raise HTTPException(404, "Offering not found")
    return found[0]


def _base(b: Bundle, elig: Eligibility) -> dict:
    info = b.formula_info or {}
    return {"offering_id": b.offering_id, "cycle_id": (b.cycle or {}).get("cycle_id"),
            "offering": offering_summary(b), "data_status": b.data_status, "source_url": info.get("source_url"),
            "eligibility": _elig_dict(elig), "eligibility_status": elig.status, "disclaimer": DISCLAIMER}


def _unavailable(b: Bundle, base: dict) -> dict | None:
    """The system never invents a result without a verified formula and merit history."""
    if b.formula is None or b.formula.model_type == "TEXT_ONLY" or not b.formula.components:
        return base | {"status": "CALCULATION_NOT_AVAILABLE",
                       "message": "No verified merit formula is available for this program yet. "
                                  "Eligibility and test information are shown; see the official source for merit."}
    if not b.history:
        return base | {"status": "NO_MERIT_HISTORY",
                       "message": "There is no merit history for this program, so no chance level is given."}
    return None


def _breakdown(lines) -> list[dict]:
    return [{"component": ln.source_type, "weight": ln.weight, "percentage": ln.pct,
             "points": None if ln.points is None else round(ln.points, 2), "status": ln.status} for ln in lines]


def required_marks(db: Session, p: RequiredMarksIn) -> dict:
    """Q1 and Q6: the percentage needed in the unknown part."""
    b = _one(db, p.offering_id, p.cycle_id, p.seat_type)
    marks, has_test = student_marks(p.student)
    elig = _elig(b, p.student, marks, has_test)
    base = _base(b, elig)
    if elig.status == NOT_ELIGIBLE:
        return base | {"status": "NOT_ELIGIBLE", "message": "Eligibility is checked first. See the reasons and "
                       "try the recommendations for other programs.", "show_alternatives": True}
    if (na := _unavailable(b, base)) is not None:
        return na
    formula = b.formula
    unknown = [c.source_type for c in formula.components if not resolve_mark(c.source_type, marks).known]
    solve_for = (p.solve_for or "").upper() or (unknown[0] if unknown else None)
    if solve_for is None:
        agg = compute_aggregate(formula, marks, p.student.claimed_bonuses)
        ch = assess(agg.total, b.history)
        return base | {"status": "ALL_MARKS_KNOWN", "aggregate": agg.total, "breakdown": _breakdown(agg.lines),
                       "chance": _chance_dict(ch), "is_estimate": agg.is_estimate,
                       "message": "All marks are known, so the chance is shown instead."}
    if solve_for not in [c.source_type for c in formula.components]:
        raise HTTPException(422, f"{solve_for} is not part of this formula. Parts: "
                                 f"{[c.source_type for c in formula.components]}")
    assume = _assumption(p, marks)
    scen = {}
    for name, closing in scenario_values(b.history).items():
        r = solve_required(formula, marks, closing, solve_for, p.student.claimed_bonuses, p.assumptions, assume)
        scen[name] = {"closing_merit": round(closing, 2), "required_pct": r.required_pct,
                      "effective_pct": r.effective_pct, "feasibility": r.feasibility}
    main = solve_required(formula, marks, scen["expected"]["closing_merit"], solve_for,
                          p.student.claimed_bonuses, p.assumptions, assume)
    if main.status != "OK":
        return base | {"status": main.status, "solve_for": solve_for, "missing": main.missing, "notes": main.notes,
                       "message": "Enter at least one mark, or give assumptions for the unknown parts."}
    notes = list(main.notes)
    if main.assumed:
        notes.append(f"Assumed {assume:g}% for: {', '.join(main.assumed)} (change with 'assumptions').")
    return base | {"status": "OK", "solve_for": solve_for, "closing_merit_used": scen["expected"]["closing_merit"],
                   "required_pct": main.required_pct, "effective_pct": main.effective_pct,
                   "feasibility": main.feasibility, "points_known": main.points_known,
                   "points_needed": main.points_needed, "bonus": main.bonus, "is_estimate": main.is_estimate,
                   "assumed": main.assumed, "breakdown": _breakdown(main.lines), "scenarios": scen,
                   "merit_history": [{"year": y, "closing_merit": v} for y, v in b.history], "notes": notes,
                   "show_alternatives": main.feasibility == "NOT_POSSIBLE"}


def _chance_dict(ch) -> dict:
    return {"level": ch.level, "gap": ch.gap, "baseline": ch.baseline, "tolerance": ch.tolerance,
            "years_used": ch.years_used, "scenarios": ch.scenarios}


def chance(db: Session, p: ChanceIn) -> dict:
    """Q2: can I get admission with my current marks?"""
    b = _one(db, p.offering_id, p.cycle_id, p.seat_type)
    marks, has_test = student_marks(p.student)
    elig = _elig(b, p.student, marks, has_test)
    base = _base(b, elig)
    if elig.status == NOT_ELIGIBLE:
        return base | {"status": "NOT_ELIGIBLE", "show_alternatives": True,
                       "message": "Eligibility is checked first. See the reasons."}
    if (na := _unavailable(b, base)) is not None:
        return na
    assume = _assumption(p, marks)
    agg = compute_aggregate(b.formula, marks, p.student.claimed_bonuses, p.assumptions, assume)
    if agg.missing:
        return base | {"status": "INCOMPLETE", "missing": agg.missing, "breakdown": _breakdown(agg.lines),
                       "message": "Enter at least one mark, or give assumptions for the unknown parts."}
    if agg.failed_minimums:
        elig = _elig(b, p.student, marks, has_test, agg.failed_minimums)
        base = _base(b, elig)
        return base | {"status": "NOT_ELIGIBLE", "show_alternatives": True, "aggregate": agg.total,
                       "breakdown": _breakdown(agg.lines),
                       "message": "A minimum requirement is not met, even if the total is high."}
    ch = assess(agg.total, b.history)
    notes = []
    if agg.assumed:
        notes.append(f"Assumed {assume:g}% for: {', '.join(agg.assumed)}.")
    return base | {"status": "OK", "aggregate": agg.total, "bonus": agg.bonus, "breakdown": _breakdown(agg.lines),
                   "chance": _chance_dict(ch), "is_estimate": agg.is_estimate, "assumed": agg.assumed,
                   "notes": notes, "show_alternatives": ch.level in ("LOW", "VERY_LOW"),
                   "merit_history": [{"year": y, "closing_merit": v} for y, v in b.history]}


def eligible_programs(db: Session, p: EligibleProgramsIn) -> dict:
    """Q4: which programs can I study with my background?"""
    marks, has_test = student_marks(p.student)
    bundles = load_bundles(db, level=p.student.level, field_of_study=p.field_of_study, province_id=p.province_id,
                           limit=p.limit)
    groups: dict[str, list] = {"ELIGIBLE": [], "ELIGIBLE_WITH_CONDITIONS": [], "NOT_ELIGIBLE": []}
    for b in bundles:
        e = _elig(b, p.student, marks, has_test)
        groups[e.status].append({"offering": offering_summary(b), "reasons": e.reasons,
                                 "conditions": e.conditions})
    return {"counts": {k: len(v) for k, v in groups.items()}, "groups": groups, "disclaimer": DISCLAIMER}


def recommend(db: Session, p: RecommendIn) -> dict:
    """Q3, Q5 and Q6: Safe, Target and Reach lists. With `assume_unknown_pct` = X this answers
    'if I score X%, where can I get admission?'."""
    marks, has_test = student_marks(p.student)
    assume = _assumption(p, marks)
    bundles = load_bundles(db, level=p.student.level, field_of_study=p.field_of_study, province_id=p.province_id,
                           sector=p.sector, seat_type=p.seat_type)
    out = {"SAFE": [], "TARGET": [], "REACH": []}
    skipped = {"not_eligible": 0, "no_verified_data": 0, "incomplete_marks": 0, "very_low_chance": 0,
               "over_fee_limit": 0, "minimum_not_met": 0}
    for b in bundles:
        if b.data_status != "VERIFIED":
            skipped["no_verified_data"] += 1
            continue
        if p.max_fee is not None and b.fee is not None and b.fee > p.max_fee:
            skipped["over_fee_limit"] += 1
            continue
        elig = _elig(b, p.student, marks, has_test)
        if elig.status == NOT_ELIGIBLE:
            skipped["not_eligible"] += 1
            continue
        agg = compute_aggregate(b.formula, marks, p.student.claimed_bonuses, p.assumptions, assume)
        if agg.missing:
            skipped["incomplete_marks"] += 1
            continue
        if agg.failed_minimums:
            skipped["minimum_not_met"] += 1
            continue
        ch = assess(agg.total, b.history)
        group = GROUPS.get(ch.level)
        if group is None:
            skipped["very_low_chance"] += 1
            continue
        out[group].append({"offering": offering_summary(b), "aggregate": agg.total, "chance": _chance_dict(ch),
                           "eligibility": _elig_dict(elig), "is_estimate": agg.is_estimate,
                           "tests_required": [t.test_name for t in b.tests if t.is_required],
                           "offering_id": b.offering_id, "cycle_id": (b.cycle or {}).get("cycle_id"),
                           "eligibility_status": elig.status, "chance_level": ch.level,
                           "match_score": max(0.0, min(100.0, round(50 + 5 * (ch.gap or 0), 2))),
                           "summary": f"{group}: aggregate {agg.total} vs baseline {ch.baseline}"})
    total_found = {k: len(v) for k, v in out.items()}
    for k in out:
        out[k] = sorted(out[k], key=lambda r: r["chance"]["gap"], reverse=True)[: p.per_group_limit]
    return {"counts": total_found, "groups": out, "skipped": skipped, "programs_considered": len(bundles),
            "assumed_unknown_pct": assume, "coverage_note":
            f"{skipped['no_verified_data']} of {len(bundles)} programs have no verified data yet and are not ranked.",
            "disclaimer": DISCLAIMER}
