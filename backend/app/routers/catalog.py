"""Public endpoints: no login needed."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_optional_user
from app.models import UniversityRequest, User
from app.schemas.catalog import (OfferingDetail, OfferingSummary, ProgramOut, TestOut, UniversityOut,
                                 UniversityRequestIn)
from app.services import catalog
from app.services.student import get_or_create_profile

router = APIRouter(tags=["catalog"])
Level = Literal["UNDERGRADUATE", "MASTERS"]


@router.get("/universities", response_model=list[UniversityOut])
def universities(q: str | None = None, province_id: int | None = None, sector: Literal["PUBLIC", "PRIVATE"] | None = None,
                 data_status: Literal["UNVERIFIED", "PARTIAL", "VERIFIED"] | None = None,
                 limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return catalog.list_universities(db, q, province_id, sector, data_status, limit, offset)


@router.get("/universities/{university_id}", response_model=UniversityOut)
def university(university_id: int, db: Session = Depends(get_db)):
    return catalog.get_university(db, university_id)


@router.get("/programs", response_model=list[ProgramOut])
def programs(q: str | None = None, level: Level | None = None, field_of_study: str | None = None,
             limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return catalog.list_programs(db, q, level, field_of_study, limit, offset)


@router.get("/offerings", response_model=list[OfferingSummary])
def offerings(q: str | None = Query(None, description="university or program name"), level: Level | None = None,
              field_of_study: str | None = None, province_id: int | None = None,
              sector: Literal["PUBLIC", "PRIVATE"] | None = None, university_id: int | None = None,
              limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return catalog.list_offerings(db, search=q, level=level, field_of_study=field_of_study,
                                  province_id=province_id, sector=sector, university_id=university_id,
                                  limit=limit, offset=offset)


@router.get("/offerings/compare", response_model=list[OfferingDetail])
def compare(offering_ids: str = Query(..., description="2 or 3 ids, e.g. 1,2,3"), db: Session = Depends(get_db)):
    ids = [int(x) for x in offering_ids.split(",") if x.strip().isdigit()]
    return catalog.compare(db, ids)


@router.get("/offerings/{offering_id}", response_model=OfferingDetail)
def offering(offering_id: int, cycle_id: int | None = None, seat_type: str = "OPEN", db: Session = Depends(get_db)):
    return catalog.get_offering_detail(db, offering_id, cycle_id, seat_type)


@router.get("/offerings/{offering_id}/merit-history")
def merit_history(offering_id: int, db: Session = Depends(get_db)):
    return catalog.merit_history(db, offering_id)


@router.get("/tests", response_model=list[TestOut])
def tests(db: Session = Depends(get_db)):
    return catalog.list_tests(db)


@router.get("/events")
def events(from_date: date | None = None, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    return catalog.list_events(db, from_date, limit)


@router.post("/university-requests", status_code=201)
def request_university(body: UniversityRequestIn, db: Session = Depends(get_db),
                       user: User | None = Depends(get_optional_user)):
    """'Request this university': works for guests and for logged-in students."""
    profile_id = get_or_create_profile(db, user).profile_id if user else None
    req = UniversityRequest(profile_id=profile_id, university_name=body.university_name,
                            requested_program=body.requested_program)
    db.add(req)
    db.commit()
    return {"request_id": req.request_id, "request_status": "PENDING"}
