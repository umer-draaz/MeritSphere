from datetime import date, datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, Integer, SmallInteger, String, Text, text

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Num

NOW = text("CURRENT_TIMESTAMP")


class AdmissionCycle(Base):
    __tablename__ = "admission_cycles"
    cycle_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    offering_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("program_offerings.offering_id"))
    cycle_name: Mapped[str] = mapped_column(String(50))
    admission_year: Mapped[int] = mapped_column(SmallInteger)
    application_start_date: Mapped[Optional[date]] = mapped_column(Date)
    application_end_date: Mapped[Optional[date]] = mapped_column(Date)
    cycle_status: Mapped[str] = mapped_column(String(20), server_default=text("'UPCOMING'"))


class EligibilityRule(Base):
    __tablename__ = "eligibility_rules"
    rule_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    offering_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("program_offerings.offering_id"))
    cycle_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    qualification_group: Mapped[Optional[str]] = mapped_column(String(100))
    minimum_percentage: Mapped[Optional[float]] = mapped_column(Num(5, 2))
    required_subjects: Mapped[Optional[str]] = mapped_column(Text)
    additional_requirements: Mapped[Optional[str]] = mapped_column(Text)


class Test(Base):
    __tablename__ = "tests"
    __test__ = False  # not a pytest class
    test_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    test_name: Mapped[str] = mapped_column(String(100), unique=True)
    test_category: Mapped[Optional[str]] = mapped_column(String(50))
    conducting_body: Mapped[Optional[str]] = mapped_column(String(150))
    description: Mapped[Optional[str]] = mapped_column(Text)
    validity_period: Mapped[Optional[int]] = mapped_column(Integer)
    official_url: Mapped[Optional[str]] = mapped_column(String(500))


class ProgramTestRequirement(Base):
    __tablename__ = "program_test_requirements"
    requirement_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    offering_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("program_offerings.offering_id"))
    cycle_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    test_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tests.test_id"))
    is_required: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    minimum_score: Mapped[Optional[float]] = mapped_column(Num(8, 2))
    validity_months: Mapped[Optional[int]] = mapped_column(Integer)


class MeritHistory(Base):
    __tablename__ = "merit_history"
    merit_history_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    offering_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("program_offerings.offering_id"))
    admission_year: Mapped[int] = mapped_column(SmallInteger)
    quota_category: Mapped[Optional[str]] = mapped_column(String(100))
    seat_type: Mapped[Optional[str]] = mapped_column(String(100))
    closing_merit: Mapped[float] = mapped_column(Num(5, 2))
    source_url: Mapped[Optional[str]] = mapped_column(String(500))
    recorded_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)


class ProgramFee(Base):
    __tablename__ = "program_fees"
    fee_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    cycle_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("admission_cycles.cycle_id"), unique=True)
    semester_fee: Mapped[Optional[float]] = mapped_column(Num(12, 2))
    admission_fee: Mapped[Optional[float]] = mapped_column(Num(12, 2))
    other_charges: Mapped[float] = mapped_column(Num(12, 2), server_default=text("0"))
    currency: Mapped[str] = mapped_column(String(10), server_default=text("'PKR'"))


class AdmissionEvent(Base):
    __tablename__ = "admission_events"
    event_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    cycle_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("admission_cycles.cycle_id"))
    event_title: Mapped[str] = mapped_column(String(150))
    event_type: Mapped[Optional[str]] = mapped_column(String(50))
    event_date: Mapped[Optional[date]] = mapped_column(Date)
    description: Mapped[Optional[str]] = mapped_column(Text)
    official_url: Mapped[Optional[str]] = mapped_column(String(500))


class UniversityRequest(Base):
    __tablename__ = "university_requests"
    request_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    profile_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("student_profiles.profile_id"))
    university_name: Mapped[str] = mapped_column(String(200))
    requested_program: Mapped[Optional[str]] = mapped_column(String(150))
    request_status: Mapped[str] = mapped_column(String(30), server_default=text("'PENDING'"))
    requested_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
