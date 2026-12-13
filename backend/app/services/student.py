"""Logged-in student data: profile, saved marks, shortlist, calculation history."""
import logging

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import (AcademicResult, AdmissionCalculation, CalculationInput, CalculationResult, Qualification,
                        Shortlist, StudentProfile, User)
from app.schemas.engine import StudentIn
from app.schemas.student import ProfileIn, QualificationIn, ShortlistIn
from app.services.bundles import load_bundles, offering_summary

log = logging.getLogger("meritsphere")


def get_or_create_profile(db: Session, user: User) -> StudentProfile:
    profile = db.scalars(select(StudentProfile).where(StudentProfile.user_id == user.user_id)).first()
    if profile is None:
        profile = StudentProfile(user_id=user.user_id)
        db.add(profile)
        db.commit()
    return profile


def update_profile(db: Session, user: User, data: ProfileIn) -> StudentProfile:
    profile = get_or_create_profile(db, user)
    for key, value in data.model_dump().items():
        setattr(profile, key, value)
    db.commit()
    return profile


def _qualification_out(q: Qualification) -> dict:
    r = q.result
    return {"qualification_id": q.qualification_id, "qualification_type": q.qualification_type,
            "academic_group": q.academic_group, "major_field": q.major_field, "result_status": q.result_status,
            "passing_year": q.passing_year, "obtained_marks": r.obtained_marks if r else None,
            "total_marks": r.total_marks if r else None, "cgpa": r.cgpa if r else None,
            "cgpa_scale": r.cgpa_scale if r else None, "percentage": r.percentage if r else None}


def list_qualifications(db: Session, user: User) -> list[dict]:
    profile = get_or_create_profile(db, user)
    rows = db.scalars(select(Qualification).where(Qualification.profile_id == profile.profile_id)
                      .order_by(Qualification.qualification_id)).all()
    return [_qualification_out(q) for q in rows]


def replace_qualifications(db: Session, user: User, items: list[QualificationIn]) -> list[dict]:
    """The saved marks are replaced as a whole (simple for the frontend: send the full form)."""
    profile = get_or_create_profile(db, user)
    types = [i.qualification_type for i in items]
    if len(types) != len(set(types)):
        raise HTTPException(422, "Each qualification type can appear only once")
    for old in db.scalars(select(Qualification).where(Qualification.profile_id == profile.profile_id)):
        db.delete(old)
    db.flush()
    for i in items:
        q = Qualification(profile_id=profile.profile_id, qualification_type=i.qualification_type,
                          academic_group=i.academic_group, major_field=i.major_field,
                          result_status=i.result_status, passing_year=i.passing_year)
        q.result = AcademicResult(obtained_marks=i.obtained_marks, total_marks=i.total_marks, cgpa=i.cgpa,
                                  cgpa_scale=i.cgpa_scale)
        db.add(q)
    db.commit()
    return list_qualifications(db, user)


def saved_student_input(db: Session, user: User) -> dict:
    """Turns the saved marks into the `student` object the engine endpoints expect."""
    profile = get_or_create_profile(db, user)
    marks: dict[str, dict] = {}
    group = None
    for q in db.scalars(select(Qualification).where(Qualification.profile_id == profile.profile_id)):
        r = q.result
        status = "UNKNOWN" if q.result_status == "AWAITING" else q.result_status
        mark: dict = {"status": status}
        if r and r.percentage is not None:
            mark["percentage"] = r.percentage
        elif r and r.cgpa is not None and r.cgpa_scale:
            mark["cgpa"], mark["cgpa_scale"] = r.cgpa, r.cgpa_scale
        else:
            mark["status"] = "UNKNOWN"
        marks[q.qualification_type] = mark
        if q.academic_group and q.qualification_type.startswith("INTERMEDIATE"):
            group = q.academic_group
    level = profile.current_level or ("MASTERS" if "BACHELOR" in marks else "UNDERGRADUATE")
    allowed = {"MATRIC", "INTERMEDIATE", "INTERMEDIATE_PART1", "INTERMEDIATE_PART2", "BACHELOR"}
    return {"level": level, "group": group, "marks": {k: v for k, v in marks.items() if k in allowed},
            "domicile_province_id": profile.domicile_province_id}


def list_shortlist(db: Session, user: User) -> list[dict]:
    profile = get_or_create_profile(db, user)
    rows = db.scalars(select(Shortlist).where(Shortlist.profile_id == profile.profile_id)
                      .order_by(Shortlist.added_at.desc())).all()
    bundles = {b.offering_id: b for b in load_bundles(
        db, offering_ids=[r.offering_id for r in rows], active_only=False)} if rows else {}
    return [{"shortlist_id": r.shortlist_id, "added_at": r.added_at, "notes": r.notes, "cycle_id": r.cycle_id,
             "offering": offering_summary(bundles[r.offering_id]) if r.offering_id in bundles else None}
            for r in rows]


def add_to_shortlist(db: Session, user: User, data: ShortlistIn) -> dict:
    profile = get_or_create_profile(db, user)
    item = Shortlist(profile_id=profile.profile_id, offering_id=data.offering_id, cycle_id=data.cycle_id,
                     notes=data.notes)
    db.add(item)
    db.commit()          # database errors (duplicate, wrong cycle) become clear 409 responses in main.py
    return {"shortlist_id": item.shortlist_id}


def remove_from_shortlist(db: Session, user: User, shortlist_id: int) -> None:
    profile = get_or_create_profile(db, user)
    item = db.get(Shortlist, shortlist_id)
    if item is None or item.profile_id != profile.profile_id:
        raise HTTPException(404, "Shortlist item not found")
    db.delete(item)
    db.commit()


def list_calculations(db: Session, user: User, limit: int = 50) -> list[dict]:
    profile = get_or_create_profile(db, user)
    calcs = db.scalars(select(AdmissionCalculation).where(AdmissionCalculation.profile_id == profile.profile_id)
                       .order_by(AdmissionCalculation.created_at.desc(), AdmissionCalculation.calculation_id.desc())
                       .limit(limit)).all()
    out = []
    for c in calcs:
        results = db.scalars(select(CalculationResult).where(CalculationResult.calculation_id == c.calculation_id)
                             .order_by(CalculationResult.recommendation_rank, CalculationResult.result_id)).all()
        out.append({"calculation_id": c.calculation_id, "calculation_type": c.calculation_type,
                    "created_at": c.created_at,
                    "results": [{"offering_id": r.offering_id, "cycle_id": r.cycle_id,
                                 "eligibility_status": r.eligibility_status, "required_marks": r.required_marks,
                                 "chance_level": r.historical_competitiveness, "rank": r.recommendation_rank,
                                 "match_score": r.match_score, "summary": r.result_summary} for r in results]})
    return out


def save_calculation(db: Session, user: User, calc_type: str, student: StudentIn, results: list[dict]) -> None:
    """Called by the engine endpoints when a logged-in student asks something. Guests are never stored.
    A failure here must not break the answer the student is waiting for."""
    try:
        profile = get_or_create_profile(db, user)
        calc = AdmissionCalculation(profile_id=profile.profile_id, calculation_type=calc_type,
                                    calculation_status="COMPLETED")
        db.add(calc)
        db.flush()
        for key, m in student.marks.items():
            pct = m.to_pct()
            db.add(CalculationInput(calculation_id=calc.calculation_id, component_name=key, obtained_marks=pct,
                                    total_marks=100 if pct is not None else None, result_status=m.status))
        for rank, r in enumerate(results, 1):
            if not r.get("offering_id"):
                continue
            db.add(CalculationResult(
                calculation_id=calc.calculation_id, offering_id=r["offering_id"], cycle_id=r.get("cycle_id"),
                eligibility_status=r.get("eligibility_status"), required_marks=r.get("required_pct"),
                historical_competitiveness=(r.get("chance") or {}).get("level") if isinstance(r.get("chance"), dict)
                else r.get("chance_level"),
                recommendation_rank=rank if calc_type == "RECOMMEND" else None, match_score=r.get("match_score"),
                result_summary=r.get("summary") or r.get("message")))
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        log.exception("Could not save calculation history")
