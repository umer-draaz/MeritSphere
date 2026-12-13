from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Num

NOW = text("CURRENT_TIMESTAMP")


class Shortlist(Base):
    __tablename__ = "shortlists"
    shortlist_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    profile_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student_profiles.profile_id"))
    offering_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("program_offerings.offering_id"))
    cycle_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    added_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class AdmissionCalculation(Base):
    __tablename__ = "admission_calculations"
    calculation_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    profile_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student_profiles.profile_id"))
    calculation_type: Mapped[Optional[str]] = mapped_column(String(50))
    calculation_status: Mapped[str] = mapped_column(String(30), server_default=text("'COMPLETED'"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)


class CalculationInput(Base):
    __tablename__ = "calculation_inputs"
    input_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    calculation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("admission_calculations.calculation_id"))
    qualification_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    component_name: Mapped[str] = mapped_column(String(100))
    obtained_marks: Mapped[Optional[float]] = mapped_column(Num(10, 2))
    total_marks: Mapped[Optional[float]] = mapped_column(Num(10, 2))
    result_status: Mapped[str] = mapped_column(String(20), server_default=text("'FINAL'"))


class CalculationResult(Base):
    __tablename__ = "calculation_results"
    result_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    calculation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("admission_calculations.calculation_id"))
    offering_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("program_offerings.offering_id"))
    cycle_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    eligibility_status: Mapped[Optional[str]] = mapped_column(String(30))
    required_marks: Mapped[Optional[float]] = mapped_column(Num(10, 2))
    historical_competitiveness: Mapped[Optional[str]] = mapped_column(String(50))
    recommendation_rank: Mapped[Optional[int]] = mapped_column(SmallInteger)
    match_score: Mapped[Optional[float]] = mapped_column(Num(5, 2))
    result_summary: Mapped[Optional[str]] = mapped_column(Text)
    calculated_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
