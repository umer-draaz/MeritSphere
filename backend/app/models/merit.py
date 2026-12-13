"""Generic merit formula tables: one formula per offering + cycle, built from components."""
from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Num

NOW = text("CURRENT_TIMESTAMP")


class MeritFormula(Base):
    __tablename__ = "merit_formulas"
    formula_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    offering_id: Mapped[int] = mapped_column(BigInteger)
    cycle_id: Mapped[int] = mapped_column(BigInteger)
    seat_type: Mapped[Optional[str]] = mapped_column(String(100))
    formula_name: Mapped[Optional[str]] = mapped_column(String(150))
    model_type: Mapped[str] = mapped_column(String(30), server_default=text("'WEIGHTED'"))
    minimum_overall_percentage: Mapped[Optional[float]] = mapped_column(Num(5, 2))
    formula_text: Mapped[Optional[str]] = mapped_column(Text)
    source_url: Mapped[Optional[str]] = mapped_column(String(500))
    scraped_record_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    data_status: Mapped[str] = mapped_column(String(20), server_default=text("'DRAFT'"))
    verified_by_user_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.user_id"))
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)


class MeritComponent(Base):
    __tablename__ = "merit_components"
    component_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    formula_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("merit_formulas.formula_id"))
    source_type: Mapped[str] = mapped_column(String(30))
    test_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("tests.test_id"))
    component_label: Mapped[Optional[str]] = mapped_column(String(100))
    weight: Mapped[float] = mapped_column(Num(5, 2))
    maximum_marks: Mapped[Optional[float]] = mapped_column(Num(10, 2))
    minimum_percentage: Mapped[Optional[float]] = mapped_column(Num(5, 2))
    normalisation_method: Mapped[str] = mapped_column(String(30), server_default=text("'MARKS_OVER_TOTAL'"))
    normalisation_note: Mapped[Optional[str]] = mapped_column(Text)
    display_order: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))


class MeritBonusRule(Base):
    __tablename__ = "merit_bonus_rules"
    bonus_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    formula_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("merit_formulas.formula_id"))
    bonus_type: Mapped[str] = mapped_column(String(50))
    description: Mapped[Optional[str]] = mapped_column(Text)
    bonus_marks: Mapped[float] = mapped_column(Num(6, 2))
    bonus_unit: Mapped[str] = mapped_column(String(10), server_default=text("'POINTS'"))
    maximum_bonus: Mapped[Optional[float]] = mapped_column(Num(6, 2))
    condition_text: Mapped[Optional[str]] = mapped_column(Text)


class MeritStage(Base):
    __tablename__ = "merit_stages"
    stage_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    formula_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("merit_formulas.formula_id"))
    stage_order: Mapped[int] = mapped_column(SmallInteger)
    stage_type: Mapped[str] = mapped_column(String(30))
    stage_name: Mapped[Optional[str]] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_calculable: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
