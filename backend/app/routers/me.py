"""Endpoints for the logged-in student."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.student import ProfileIn, ProfileOut, QualificationIn, QualificationOut, ShortlistIn
from app.services import student as svc

router = APIRouter(prefix="/me", tags=["student"])


@router.get("/profile", response_model=ProfileOut)
def get_profile(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.get_or_create_profile(db, user)


@router.put("/profile", response_model=ProfileOut)
def put_profile(body: ProfileIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.update_profile(db, user, body)


@router.get("/qualifications", response_model=list[QualificationOut])
def get_qualifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.list_qualifications(db, user)


@router.put("/qualifications", response_model=list[QualificationOut])
def put_qualifications(body: list[QualificationIn], db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    return svc.replace_qualifications(db, user, body)


@router.get("/engine-input")
def engine_input(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Saved marks in the exact shape the /engine endpoints expect as `student`."""
    return svc.saved_student_input(db, user)


@router.get("/shortlist")
def get_shortlist(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.list_shortlist(db, user)


@router.post("/shortlist", status_code=201)
def add_shortlist(body: ShortlistIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.add_to_shortlist(db, user, body)


@router.delete("/shortlist/{shortlist_id}", status_code=204)
def delete_shortlist(shortlist_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    svc.remove_from_shortlist(db, user, shortlist_id)


@router.get("/calculations")
def calculations(limit: int = 50, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.list_calculations(db, user, limit)
