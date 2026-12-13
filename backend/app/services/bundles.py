"""Loads everything the API and the engine need about program offerings, in a few queries.

One Bundle = one program offering with its chosen admission cycle, its (verified) merit formula,
merit history, eligibility rules, test requirements and fee. The engine receives plain objects
built here, so the engine itself never touches the database.
"""
from dataclasses import dataclass, field

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.engine.eligibility import RequiredTest, Rule
from app.engine.types import Bonus, Component, Formula
from app.models import (AdmissionCycle, Campus, EligibilityRule, MeritBonusRule, MeritComponent, MeritFormula,
                        MeritHistory, MeritStage, Program, ProgramFee, ProgramOffering, ProgramTestRequirement,
                        Test, University)


@dataclass
class Bundle:
    offering_id: int
    university_id: int
    university_name: str
    university_status: str
    sector: str | None
    province_id: int | None
    program_id: int
    program_name: str
    academic_level: str
    field_of_study: str | None
    duration_years: float | None
    semester_type: str | None
    campus_name: str | None
    cycle: dict | None = None
    fee: float | None = None
    formula: Formula | None = None            # only when VERIFIED (the engine never uses drafts)
    formula_info: dict | None = None          # shown to users with its status and source
    history: list[tuple[int, float]] = field(default_factory=list)   # (year, closing merit)
    history_rows: list[dict] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)
    rule_rows: list[dict] = field(default_factory=list)
    tests: list[RequiredTest] = field(default_factory=list)
    test_rows: list[dict] = field(default_factory=list)
    data_status: str = "BASIC"


def _cycle_dict(c: AdmissionCycle) -> dict:
    return {"cycle_id": c.cycle_id, "cycle_name": c.cycle_name, "admission_year": c.admission_year,
            "application_start_date": c.application_start_date, "application_end_date": c.application_end_date,
            "cycle_status": c.cycle_status}


def _pick_formula(rows: list[MeritFormula], seat_type: str) -> MeritFormula | None:
    exact = [f for f in rows if f.seat_type and f.seat_type.lower() == seat_type.lower()]
    generic = [f for f in rows if f.seat_type is None]
    return (exact or generic or [None])[0]


def load_bundles(db: Session, *, offering_ids: list[int] | None = None, level: str | None = None,
                 field_of_study: str | None = None, province_id: int | None = None, sector: str | None = None,
                 university_id: int | None = None, search: str | None = None, seat_type: str = "OPEN",
                 cycle_id: int | None = None, limit: int | None = None, offset: int = 0,
                 active_only: bool = True) -> list[Bundle]:
    q = (select(ProgramOffering, University, Program, Campus.campus_name)
         .join(University, University.university_id == ProgramOffering.university_id)
         .join(Program, Program.program_id == ProgramOffering.program_id)
         .outerjoin(Campus, Campus.campus_id == ProgramOffering.campus_id))
    if offering_ids is not None:
        q = q.where(ProgramOffering.offering_id.in_(offering_ids))
    if active_only:
        q = q.where(ProgramOffering.is_active.is_(True))
    if level:
        q = q.where(Program.academic_level == level)
    if field_of_study:
        q = q.where(Program.field_of_study.ilike(f"%{field_of_study}%"))
    if province_id:
        q = q.where(University.province_id == province_id)
    if sector:
        q = q.where(University.sector == sector)
    if university_id:
        q = q.where(University.university_id == university_id)
    if search:
        like = f"%{search}%"
        q = q.where(or_(University.university_name.ilike(like), Program.program_name.ilike(like)))
    q = q.order_by(University.university_name, Program.program_name, ProgramOffering.offering_id)
    if limit:
        q = q.limit(limit).offset(offset)
    rows = db.execute(q).all()
    if not rows:
        return []
    ids = [r[0].offering_id for r in rows]

    cycles: dict[int, list[AdmissionCycle]] = {}
    for c in db.scalars(select(AdmissionCycle).where(AdmissionCycle.offering_id.in_(ids))
                        .order_by(AdmissionCycle.admission_year.desc(), AdmissionCycle.cycle_id.desc())):
        cycles.setdefault(c.offering_id, []).append(c)

    formulas: dict[tuple[int, int], list[MeritFormula]] = {}
    for f in db.scalars(select(MeritFormula).where(MeritFormula.offering_id.in_(ids))):
        formulas.setdefault((f.offering_id, f.cycle_id), []).append(f)

    # choose the cycle: the one asked for, else the newest cycle with a verified formula, else the newest
    chosen: dict[int, AdmissionCycle | None] = {}
    for oid in ids:
        options = cycles.get(oid, [])
        pick = None
        if cycle_id is not None:
            pick = next((c for c in options if c.cycle_id == cycle_id), None)
        else:
            for c in options:
                f = _pick_formula(formulas.get((oid, c.cycle_id), []), seat_type)
                if f is not None and f.data_status == "VERIFIED":
                    pick = c
                    break
            pick = pick or (options[0] if options else None)
        chosen[oid] = pick

    chosen_formula: dict[int, MeritFormula | None] = {
        oid: (_pick_formula(formulas.get((oid, c.cycle_id), []), seat_type) if c else None)
        for oid, c in chosen.items()}
    formula_ids = [f.formula_id for f in chosen_formula.values() if f]
    comps: dict[int, list[MeritComponent]] = {}
    bonuses: dict[int, list[MeritBonusRule]] = {}
    stages: dict[int, list[MeritStage]] = {}
    if formula_ids:
        for c in db.scalars(select(MeritComponent).where(MeritComponent.formula_id.in_(formula_ids))
                            .order_by(MeritComponent.display_order, MeritComponent.component_id)):
            comps.setdefault(c.formula_id, []).append(c)
        for b in db.scalars(select(MeritBonusRule).where(MeritBonusRule.formula_id.in_(formula_ids))):
            bonuses.setdefault(b.formula_id, []).append(b)
        for s in db.scalars(select(MeritStage).where(MeritStage.formula_id.in_(formula_ids))
                            .order_by(MeritStage.stage_order)):
            stages.setdefault(s.formula_id, []).append(s)

    # merit history for the requested seat type (rows with no seat type count as open merit), no quota rows
    history: dict[int, dict[int, tuple[float, bool]]] = {}
    history_rows: dict[int, list[dict]] = {}
    for h in db.scalars(select(MeritHistory).where(
            MeritHistory.offering_id.in_(ids), MeritHistory.quota_category.is_(None),
            or_(MeritHistory.seat_type.is_(None), func.lower(MeritHistory.seat_type) == seat_type.lower()))
            .order_by(MeritHistory.admission_year.desc())):
        exact = h.seat_type is not None
        per_year = history.setdefault(h.offering_id, {})
        if h.admission_year not in per_year or (exact and not per_year[h.admission_year][1]):
            per_year[h.admission_year] = (h.closing_merit, exact)
        history_rows.setdefault(h.offering_id, []).append(
            {"year": h.admission_year, "closing_merit": h.closing_merit, "seat_type": h.seat_type,
             "source_url": h.source_url})

    rules_all = {oid: [] for oid in ids}
    for r in db.scalars(select(EligibilityRule).where(EligibilityRule.offering_id.in_(ids))):
        rules_all[r.offering_id].append(r)
    tests_all = {oid: [] for oid in ids}
    for t, name in db.execute(select(ProgramTestRequirement, Test.test_name)
                              .join(Test, Test.test_id == ProgramTestRequirement.test_id)
                              .where(ProgramTestRequirement.offering_id.in_(ids))):
        tests_all[t.offering_id].append((t, name))

    chosen_cycle_ids = [c.cycle_id for c in chosen.values() if c]
    fees = {}
    if chosen_cycle_ids:
        fees = {f.cycle_id: f for f in db.scalars(select(ProgramFee).where(ProgramFee.cycle_id.in_(chosen_cycle_ids)))}

    bundles: list[Bundle] = []
    for off, uni, prog, campus_name in rows:
        oid = off.offering_id
        cyc = chosen[oid]
        b = Bundle(oid, uni.university_id, uni.university_name, uni.data_status, uni.sector, uni.province_id,
                   prog.program_id, prog.program_name, prog.academic_level, prog.field_of_study,
                   prog.duration_years, off.semester_type, campus_name)
        b.cycle = _cycle_dict(cyc) if cyc else None
        fee = fees.get(cyc.cycle_id) if cyc else None
        if fee is not None:
            b.fee = fee.semester_fee          # fee per semester
        # rules and tests that apply to the chosen cycle (rows with no cycle apply to every cycle)
        cid = cyc.cycle_id if cyc else None
        for r in rules_all[oid]:
            if r.cycle_id is None or r.cycle_id == cid:
                b.rules.append(Rule(r.qualification_group, r.minimum_percentage, r.required_subjects,
                                    r.additional_requirements))
                b.rule_rows.append({"qualification_group": r.qualification_group,
                                    "minimum_percentage": r.minimum_percentage,
                                    "required_subjects": r.required_subjects,
                                    "additional_requirements": r.additional_requirements})
        for t, name in tests_all[oid]:
            if t.cycle_id is None or t.cycle_id == cid:
                b.tests.append(RequiredTest(name, t.is_required, t.minimum_score))
                b.test_rows.append({"test_name": name, "is_required": t.is_required,
                                    "minimum_score": t.minimum_score, "validity_months": t.validity_months})
        b.history = sorted(((y, v) for y, (v, _) in history.get(oid, {}).items()), reverse=True)
        b.history_rows = history_rows.get(oid, [])
        f = chosen_formula[oid]
        if f is not None:
            frows = comps.get(f.formula_id, [])
            brows = bonuses.get(f.formula_id, [])
            b.formula_info = {
                "formula_id": f.formula_id, "formula_name": f.formula_name, "model_type": f.model_type,
                "data_status": f.data_status, "source_url": f.source_url, "formula_text": f.formula_text,
                "minimum_overall_percentage": f.minimum_overall_percentage,
                "components": [{"source_type": c.source_type, "weight": c.weight,
                                "minimum_percentage": c.minimum_percentage, "label": c.component_label}
                               for c in frows],
                "bonus_rules": [{"bonus_type": x.bonus_type, "bonus_marks": x.bonus_marks,
                                 "maximum_bonus": x.maximum_bonus, "condition_text": x.condition_text}
                                for x in brows],
                "stages": [{"stage_order": s.stage_order, "stage_type": s.stage_type, "stage_name": s.stage_name,
                            "is_calculable": s.is_calculable} for s in stages.get(f.formula_id, [])]}
            if f.data_status == "VERIFIED":
                b.formula = Formula(
                    f.model_type, [Component(c.source_type, c.weight, c.minimum_percentage) for c in frows],
                    [Bonus(x.bonus_type, x.bonus_marks, x.maximum_bonus) for x in brows],
                    f.minimum_overall_percentage, f.formula_id)
        if b.formula is not None and b.history:
            b.data_status = "VERIFIED"
        elif b.formula_info or b.history or b.rules:
            b.data_status = "PARTIAL"
        bundles.append(b)
    return bundles


def offering_summary(b: Bundle) -> dict:
    info = b.formula_info or {}
    return {"offering_id": b.offering_id, "university_id": b.university_id, "university_name": b.university_name,
            "university_status": b.university_status, "sector": b.sector, "province_id": b.province_id,
            "program_id": b.program_id, "program_name": b.program_name, "academic_level": b.academic_level,
            "field_of_study": b.field_of_study, "duration_years": b.duration_years,
            "semester_type": b.semester_type, "campus_name": b.campus_name, "cycle": b.cycle, "fee": b.fee,
            "data_status": b.data_status, "formula_status": info.get("data_status"),
            "source_url": info.get("source_url")}
