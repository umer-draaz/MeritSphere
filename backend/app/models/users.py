from datetime import date, datetime
from typing import Optional

from sqlalchemy import (BigInteger, Boolean, Computed, Date, DateTime, ForeignKey, Integer, SmallInteger,
                        String, Text, text)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, Num

NOW = text("CURRENT_TIMESTAMP")


class User(Base):
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(30), server_default=text("'STUDENT'"))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    profile_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id"), unique=True)
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date)
    gender: Mapped[Optional[str]] = mapped_column(String(20))
    domicile_province_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("provinces.province_id"))
    domicile_district_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("districts.district_id"))
    current_level: Mapped[Optional[str]] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)


class Qualification(Base):
    __tablename__ = "qualifications"
    qualification_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    profile_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student_profiles.profile_id"))
    qualification_type: Mapped[str] = mapped_column(String(50))
    academic_group: Mapped[Optional[str]] = mapped_column(String(100))
    major_field: Mapped[Optional[str]] = mapped_column(String(100))
    result_status: Mapped[str] = mapped_column(String(20), server_default=text("'FINAL'"))
    passing_year: Mapped[Optional[int]] = mapped_column(SmallInteger)
    result: Mapped[Optional["AcademicResult"]] = relationship(
        back_populates="qualification", uselist=False, cascade="all, delete-orphan")


class AcademicResult(Base):
    __tablename__ = "academic_results"
    result_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    qualification_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("qualifications.qualification_id"), unique=True)
    obtained_marks: Mapped[Optional[float]] = mapped_column(Num(10, 2))
    total_marks: Mapped[Optional[float]] = mapped_column(Num(10, 2))
    percentage: Mapped[Optional[float]] = mapped_column(Num(5, 2), Computed(
        "CASE WHEN total_marks IS NOT NULL AND total_marks > 0 "
        "THEN ROUND((obtained_marks / total_marks) * 100, 2) ELSE NULL END", persisted=True))
    cgpa: Mapped[Optional[float]] = mapped_column(Num(4, 2))
    cgpa_scale: Mapped[Optional[float]] = mapped_column(Num(4, 2))
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
    qualification: Mapped[Qualification] = relationship(back_populates="result")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    log_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    admin_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.user_id"))
    action: Mapped[str] = mapped_column(String(100))
    entity_type: Mapped[Optional[str]] = mapped_column(String(100))
    entity_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    details: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=NOW)
