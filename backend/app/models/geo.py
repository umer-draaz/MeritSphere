from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Province(Base):
    __tablename__ = "provinces"
    province_id: Mapped[int] = mapped_column(primary_key=True)
    province_name: Mapped[str] = mapped_column(String(100), unique=True)


class District(Base):
    __tablename__ = "districts"
    district_id: Mapped[int] = mapped_column(primary_key=True)
    province_id: Mapped[int] = mapped_column(ForeignKey("provinces.province_id"))
    district_name: Mapped[str] = mapped_column(String(100))
