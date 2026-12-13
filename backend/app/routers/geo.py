from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.catalog import DistrictOut, ProvinceOut
from app.services import catalog

router = APIRouter(prefix="/provinces", tags=["geography"])


@router.get("", response_model=list[ProvinceOut])
def provinces(db: Session = Depends(get_db)):
    return catalog.list_provinces(db)


@router.get("/{province_id}/districts", response_model=list[DistrictOut])
def districts(province_id: int, db: Session = Depends(get_db)):
    return catalog.list_districts(db, province_id)
