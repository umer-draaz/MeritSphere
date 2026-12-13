"""Read-only catalog queries used by the public endpoints."""
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (AdmissionCycle, AdmissionEvent, District, Program, ProgramOffering, Province, Test,
                        University)
from app.services.bundles import load_bundles, offering_summary


def list_provinces(db: Session):
    return db.scalars(select(Province).order_by(Province.province_name)).all()


def list_districts(db: Session, province_id: int):
    if db.get(Province, province_id) is None:
        raise HTTPException(404, "Province not found")
    return db.scalars(select(District).where(District.province_id == province_id)
                      .order_by(District.district_name)).all()


def list_universities(db: Session, q, province_id, sector, data_status, limit, offset):
    stmt = select(University)
    if q:
        stmt = stmt.where(University.university_name.ilike(f"%{q}%") | University.abbreviation.ilike(f"%{q}%"))
    if province_id:
        stmt = stmt.where(University.province_id == province_id)
    if sector:
        stmt = stmt.where(University.sector == sector)
    if data_status:
        stmt = stmt.where(University.data_status == data_status)
    return db.scalars(stmt.order_by(University.university_name).limit(limit).offset(offset)).all()


def get_university(db: Session, university_id: int):
    uni = db.get(University, university_id)
    if uni is None:
        raise HTTPException(404, "University not found")
    return uni


def list_programs(db: Session, q, level, field_of_study, limit, offset):
    stmt = select(Program)
    if q:
        stmt = stmt.where(Program.program_name.ilike(f"%{q}%"))
    if level:
        stmt = stmt.where(Program.academic_level == level)
    if field_of_study:
        stmt = stmt.where(Program.field_of_study.ilike(f"%{field_of_study}%"))
    return db.scalars(stmt.order_by(Program.program_name).limit(limit).offset(offset)).all()


def list_tests(db: Session):
    return db.scalars(select(Test).order_by(Test.test_name)).all()


def list_offerings(db: Session, **filters) -> list[dict]:
    return [offering_summary(b) for b in load_bundles(db, **filters)]


def get_offering_detail(db: Session, offering_id: int, cycle_id: int | None = None, seat_type: str = "OPEN") -> dict:
    bundles = load_bundles(db, offering_ids=[offering_id], cycle_id=cycle_id, seat_type=seat_type, active_only=False)
    if not bundles:
        raise HTTPException(404, "Offering not found")
    b = bundles[0]
    events = []
    if b.cycle:
        events = [{"event_title": e.event_title, "event_type": e.event_type, "event_date": e.event_date,
                   "official_url": e.official_url}
                  for e in db.scalars(select(AdmissionEvent).where(AdmissionEvent.cycle_id == b.cycle["cycle_id"])
                                      .order_by(AdmissionEvent.event_date))]
    return offering_summary(b) | {"eligibility_rules": b.rule_rows, "test_requirements": b.test_rows,
                                  "merit_history": b.history_rows, "formula": b.formula_info, "events": events}


def merit_history(db: Session, offering_id: int) -> dict:
    d = get_offering_detail(db, offering_id)
    return {"offering_id": offering_id, "university_name": d["university_name"], "program_name": d["program_name"],
            "history": d["merit_history"]}


def compare(db: Session, offering_ids: list[int]) -> list[dict]:
    if not 2 <= len(offering_ids) <= 3:
        raise HTTPException(422, "Choose 2 or 3 offerings to compare")
    return [get_offering_detail(db, oid) for oid in offering_ids]


def list_events(db: Session, from_date: date | None, limit: int) -> list[dict]:
    stmt = (select(AdmissionEvent, University.university_name, Program.program_name, AdmissionCycle.cycle_name)
            .join(AdmissionCycle, AdmissionCycle.cycle_id == AdmissionEvent.cycle_id)
            .join(ProgramOffering, ProgramOffering.offering_id == AdmissionCycle.offering_id)
            .join(University, University.university_id == ProgramOffering.university_id)
            .join(Program, Program.program_id == ProgramOffering.program_id))
    if from_date:
        stmt = stmt.where(AdmissionEvent.event_date >= from_date)
    stmt = stmt.order_by(AdmissionEvent.event_date, AdmissionEvent.event_id).limit(limit)
    return [{"event_id": e.event_id, "event_title": e.event_title, "event_type": e.event_type,
             "event_date": e.event_date, "official_url": e.official_url, "university_name": u,
             "program_name": p, "cycle_name": c} for e, u, p, c in db.execute(stmt)]
