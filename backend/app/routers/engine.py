"""Calculation endpoints. Guests can use all of them; results are saved only for logged-in users."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_optional_user
from app.engine.cgpa import cgpa_to_percentage, project_cgpa
from app.models import User
from app.schemas.engine import (CgpaProjectionIn, ChanceIn, EligibleProgramsIn, RecommendIn, RequiredMarksIn)
from app.services import engine_service as svc
from app.services.student import save_calculation

router = APIRouter(prefix="/engine", tags=["engine"])


@router.post("/required-marks")
def required_marks(body: RequiredMarksIn, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    """Q1 and Q6: what do I need in the unknown part?"""
    result = svc.required_marks(db, body)
    if user:
        save_calculation(db, user, "REQUIRED_MARKS", body.student, [result])
    return result


@router.post("/chance")
def chance(body: ChanceIn, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    """Q2: with my marks, can I get admission here?"""
    result = svc.chance(db, body)
    if user:
        save_calculation(db, user, "CHANCE", body.student, [result])
    return result


@router.post("/eligible-programs")
def eligible_programs(body: EligibleProgramsIn, db: Session = Depends(get_db)):
    """Q4: which programs can I study with my background?"""
    return svc.eligible_programs(db, body)


@router.post("/recommend")
def recommend(body: RecommendIn, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    """Q3, Q5 and Q6: Safe / Target / Reach. Set assume_unknown_pct to ask 'if I score X%'."""
    result = svc.recommend(db, body)
    if user:
        ranked = [r for g in ("SAFE", "TARGET", "REACH") for r in result["groups"][g]][:20]
        save_calculation(db, user, "RECOMMEND", body.student, ranked)
    return result


@router.post("/cgpa-projection")
def cgpa_projection(body: CgpaProjectionIn):
    """Master's applicants in their final year: projected final CGPA and percentage."""
    try:
        final = project_cgpa(body.cgpa_now, body.credits_done, body.gpa_expected, body.credits_left)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return {"projected_cgpa": round(final, 2), "percentage": round(cgpa_to_percentage(final, body.scale), 2),
            "scale": body.scale}
