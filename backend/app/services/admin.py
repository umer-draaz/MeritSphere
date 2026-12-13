"""Data-entry operations for admins, data managers and reviewers."""
from datetime import datetime

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import (AuditLog, MeritBonusRule, MeritComponent, MeritFormula, MeritStage, ProgramFee, User,
                        UniversityRequest)
from app.schemas.admin import FeeIn, FormulaIn


def audit(db: Session, user: User, action: str, entity_type: str, entity_id: int | None, details: dict | None = None):
    db.add(AuditLog(admin_id=user.user_id, action=action, entity_type=entity_type, entity_id=entity_id,
                    details=details))


def create_entity(db: Session, user: User, model, data: BaseModel, pk: str, entity_type: str) -> dict:
    """Generic insert. Constraint errors from the database become 409/422 responses (see main.py)."""
    obj = model(**data.model_dump())
    db.add(obj)
    db.flush()
    new_id = getattr(obj, pk)
    audit(db, user, f"CREATE_{entity_type}", entity_type, new_id, data.model_dump(mode="json"))
    db.commit()
    return {"id": new_id}


def patch_entity(db: Session, user: User, model, entity_id: int, data: BaseModel, entity_type: str) -> dict:
    obj = db.get(model, entity_id)
    if obj is None:
        raise HTTPException(404, f"{entity_type} not found")
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(obj, key, value)
    audit(db, user, f"UPDATE_{entity_type}", entity_type, entity_id, changes)
    db.commit()
    return {"id": entity_id, "updated": list(changes)}


def upsert_fee(db: Session, user: User, data: FeeIn) -> dict:
    stmt = insert(ProgramFee).values(**data.model_dump())
    stmt = stmt.on_conflict_do_update(index_elements=["cycle_id"], set_=data.model_dump(exclude={"cycle_id"}))
    db.execute(stmt)
    audit(db, user, "UPSERT_FEE", "program_fee", data.cycle_id, data.model_dump(mode="json"))
    db.commit()
    return {"cycle_id": data.cycle_id}


def upsert_formula(db: Session, user: User, data: FormulaIn) -> dict:
    """Saves a whole formula (components, bonus rules, stages). Saving always returns it to DRAFT,
    so an edited formula must be verified again."""
    stmt = select(MeritFormula).where(MeritFormula.offering_id == data.offering_id,
                                      MeritFormula.cycle_id == data.cycle_id)
    stmt = stmt.where(MeritFormula.seat_type.is_(None) if data.seat_type is None
                      else MeritFormula.seat_type == data.seat_type)
    formula = db.scalars(stmt).first()
    fields = data.model_dump(exclude={"components", "bonus_rules", "stages"})
    if formula is None:
        formula = MeritFormula(**fields, data_status="DRAFT")
        db.add(formula)
        db.flush()
    else:
        for key, value in fields.items():
            setattr(formula, key, value)
        formula.data_status, formula.verified_by_user_id, formula.verified_at = "DRAFT", None, None
        formula.updated_at = datetime.now()
        db.flush()
        for model in (MeritComponent, MeritBonusRule, MeritStage):
            db.execute(delete(model).where(model.formula_id == formula.formula_id))
    for c in data.components:
        db.add(MeritComponent(formula_id=formula.formula_id, **c.model_dump()))
    for b in data.bonus_rules:
        db.add(MeritBonusRule(formula_id=formula.formula_id, **b.model_dump()))
    for s in data.stages:
        db.add(MeritStage(formula_id=formula.formula_id, **s.model_dump()))
    audit(db, user, "SAVE_FORMULA", "merit_formula", formula.formula_id, {"components": len(data.components)})
    db.commit()
    total = sum(c.weight for c in data.components)
    return {"formula_id": formula.formula_id, "data_status": "DRAFT", "weights_total": total,
            "ready_to_verify": data.model_type == "TEXT_ONLY" or abs(total - 100) < 0.01}


def verify_formula(db: Session, user: User, formula_id: int) -> dict:
    """The database refuses VERIFIED unless there is a source link, a verifier and weights that add up to 100."""
    formula = db.get(MeritFormula, formula_id)
    if formula is None:
        raise HTTPException(404, "Formula not found")
    if not formula.source_url:
        raise HTTPException(422, "Add the official source link to the formula before verifying it")
    formula.data_status = "VERIFIED"
    formula.verified_by_user_id = user.user_id
    formula.verified_at = datetime.now()
    audit(db, user, "VERIFY_FORMULA", "merit_formula", formula_id)
    db.commit()
    return {"formula_id": formula_id, "data_status": "VERIFIED"}


def list_requests(db: Session, status: str | None, limit: int) -> list[dict]:
    stmt = select(UniversityRequest).order_by(UniversityRequest.requested_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(UniversityRequest.request_status == status)
    return [{"request_id": r.request_id, "university_name": r.university_name,
             "requested_program": r.requested_program, "request_status": r.request_status,
             "requested_at": r.requested_at} for r in db.scalars(stmt)]
