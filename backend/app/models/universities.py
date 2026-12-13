from typing import Optional

from sqlalchemy import BigInteger, Boolean, ForeignKey, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, Num


class University(Base):
    __tablename__ = "universities"
    university_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_name: Mapped[str] = mapped_column(String(200), unique=True)
    abbreviation: Mapped[Optional[str]] = mapped_column(String(30))
    sector: Mapped[Optional[str]] = mapped_column(String(20))
    province_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("provinces.province_id"))
    district_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("districts.district_id"))
    website_url: Mapped[Optional[str]] = mapped_column(String(500))
    latitude: Mapped[Optional[float]] = mapped_column(Num(9, 6))
    longitude: Mapped[Optional[float]] = mapped_column(Num(9, 6))
    recognition_status: Mapped[Optional[str]] = mapped_column(String(50))
    data_status: Mapped[str] = mapped_column(String(30), server_default=text("'UNVERIFIED'"))
    description: Mapped[Optional[str]] = mapped_column(Text)


class Campus(Base):
    __tablename__ = "campuses"
    campus_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("universities.university_id"))
    campus_name: Mapped[str] = mapped_column(String(150))
    province_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("provinces.province_id"))
    district_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("districts.district_id"))
    address: Mapped[Optional[str]] = mapped_column(Text)
    is_main_campus: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))


class Program(Base):
    __tablename__ = "programs"
    program_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    program_name: Mapped[str] = mapped_column(String(150))
    academic_level: Mapped[str] = mapped_column(String(30))
    degree_type: Mapped[Optional[str]] = mapped_column(String(50))
    field_of_study: Mapped[Optional[str]] = mapped_column(String(100))
    duration_years: Mapped[Optional[float]] = mapped_column(Num(3, 1))
    description: Mapped[Optional[str]] = mapped_column(Text)


class ProgramOffering(Base):
    """A program at a university (and optionally a campus). Everything else hangs from this."""
    __tablename__ = "program_offerings"
    offering_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("universities.university_id"))
    campus_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    program_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("programs.program_id"))
    department: Mapped[Optional[str]] = mapped_column(String(150))
    semester_type: Mapped[Optional[str]] = mapped_column(String(30))
    study_mode: Mapped[Optional[str]] = mapped_column(String(30))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
