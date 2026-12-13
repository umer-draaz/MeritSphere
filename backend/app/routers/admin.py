"""Admin, data-manager and reviewer endpoints (login with the right role is required)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import REVIEWERS, WRITERS
from app.models import (AdmissionCycle, AdmissionEvent, EligibilityRule, MeritHistory, Program, ProgramOffering,
                        ProgramTestRequirement, Test, University, UniversityRequest, User)
from app.schemas import admin as s
from app.services import admin as svc

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/universities", status_code=201)
def create_university(body: s.UniversityIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, University, body, "university_id", "university")


@router.patch("/universities/{university_id}")
def patch_university(university_id: int, body: s.UniversityPatch, db: Session = Depends(get_db),
                     user: User = Depends(WRITERS)):
    return svc.patch_entity(db, user, University, university_id, body, "university")


@router.post("/programs", status_code=201)
def create_program(body: s.ProgramIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, Program, body, "program_id", "program")


@router.post("/offerings", status_code=201)
def create_offering(body: s.OfferingIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, ProgramOffering, body, "offering_id", "offering")


@router.post("/cycles", status_code=201)
def create_cycle(body: s.CycleIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, AdmissionCycle, body, "cycle_id", "cycle")


@router.post("/eligibility-rules", status_code=201)
def create_eligibility(body: s.EligibilityIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, EligibilityRule, body, "rule_id", "eligibility_rule")


@router.post("/tests", status_code=201)
def create_test(body: s.TestIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, Test, body, "test_id", "test")


@router.post("/test-requirements", status_code=201)
def create_test_requirement(body: s.TestRequirementIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, ProgramTestRequirement, body, "requirement_id", "test_requirement")


@router.post("/merit-history", status_code=201)
def create_merit_history(body: s.MeritHistoryIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, MeritHistory, body, "merit_history_id", "merit_history")


@router.put("/fees")
def put_fee(body: s.FeeIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.upsert_fee(db, user, body)


@router.post("/events", status_code=201)
def create_event(body: s.EventIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    return svc.create_entity(db, user, AdmissionEvent, body, "event_id", "event")


@router.put("/formulas")
def put_formula(body: s.FormulaIn, db: Session = Depends(get_db), user: User = Depends(WRITERS)):
    """Save a whole merit formula (components, bonus rules, stages). It is saved as DRAFT."""
    return svc.upsert_formula(db, user, body)


@router.post("/formulas/{formula_id}/verify")
def verify_formula(formula_id: int, db: Session = Depends(get_db), user: User = Depends(REVIEWERS)):
    """Reviewer approves. The database rejects it if weights do not add up to 100."""
    return svc.verify_formula(db, user, formula_id)


@router.get("/university-requests")
def list_requests(status: str | None = None, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db),
                  user: User = Depends(WRITERS)):
    return svc.list_requests(db, status, limit)


@router.patch("/university-requests/{request_id}")
def patch_request(request_id: int, body: s.RequestPatch, db: Session = Depends(get_db),
                  user: User = Depends(WRITERS)):
    if db.get(UniversityRequest, request_id) is None:
        raise HTTPException(404, "Request not found")
    return svc.patch_entity(db, user, UniversityRequest, request_id, body, "university_request")
