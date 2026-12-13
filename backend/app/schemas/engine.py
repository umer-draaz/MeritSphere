"""Inputs for the calculation endpoints (guests allowed, nothing is stored unless logged in)."""
from typing import Literal

from pydantic import BaseModel, Field, model_validator

MARK_KEYS = {"MATRIC", "INTERMEDIATE", "INTERMEDIATE_PART1", "INTERMEDIATE_PART2", "BACHELOR", "TEST",
             "INTERVIEW", "OTHER"}


class MarkIn(BaseModel):
    """Give ONE of: percentage, obtained + total, or cgpa + cgpa_scale."""
    percentage: float | None = Field(None, ge=0, le=100)
    obtained: float | None = Field(None, ge=0)
    total: float | None = Field(None, gt=0)
    cgpa: float | None = Field(None, ge=0)
    cgpa_scale: float | None = Field(None, gt=0)
    status: Literal["FINAL", "EXPECTED", "UNKNOWN"] = "FINAL"

    @model_validator(mode="after")
    def _check(self):
        if self.obtained is not None and self.total is not None and self.obtained > self.total:
            raise ValueError("obtained cannot be greater than total")
        if self.cgpa is not None and self.cgpa_scale is not None and self.cgpa > self.cgpa_scale:
            raise ValueError("cgpa cannot be greater than its scale")
        return self

    def to_pct(self) -> float | None:
        if self.status == "UNKNOWN":
            return None
        if self.percentage is not None:
            return self.percentage
        if self.obtained is not None and self.total is not None:
            return round(self.obtained / self.total * 100, 2)
        if self.cgpa is not None and self.cgpa_scale is not None:
            return round(self.cgpa / self.cgpa_scale * 100, 2)
        return None


class StudentIn(BaseModel):
    level: Literal["UNDERGRADUATE", "MASTERS"]
    group: str | None = None                       # Intermediate group, e.g. "ICS"
    marks: dict[str, MarkIn] = {}
    claimed_bonuses: list[str] = []                # e.g. ["HAFIZ"]
    domicile_province_id: int | None = None

    @model_validator(mode="after")
    def _keys(self):
        bad = {k for k in self.marks if k.upper() not in MARK_KEYS}
        if bad:
            raise ValueError(f"Unknown mark keys: {sorted(bad)}. Allowed: {sorted(MARK_KEYS)}")
        self.marks = {k.upper(): v for k, v in self.marks.items()}
        return self


class CalcBase(BaseModel):
    student: StudentIn
    seat_type: str = "OPEN"
    assumptions: dict[str, float] = {}             # e.g. {"TEST": 60}: assumed % for unknown parts
    assume_unknown_pct: float | None = Field(None, ge=0, le=100)   # one value for every unknown part


class RequiredMarksIn(CalcBase):
    offering_id: int
    cycle_id: int | None = None
    solve_for: str | None = None                   # default: the first unknown part of the formula


class ChanceIn(CalcBase):
    offering_id: int
    cycle_id: int | None = None


class EligibleProgramsIn(BaseModel):
    student: StudentIn
    field_of_study: str | None = None
    province_id: int | None = None
    limit: int = Field(100, ge=1, le=500)


class RecommendIn(CalcBase):
    province_id: int | None = None
    sector: Literal["PUBLIC", "PRIVATE"] | None = None
    field_of_study: str | None = None
    max_fee: float | None = Field(None, ge=0)
    per_group_limit: int = Field(10, ge=1, le=50)


class CgpaProjectionIn(BaseModel):
    cgpa_now: float = Field(ge=0)
    credits_done: float = Field(ge=0)
    gpa_expected: float = Field(ge=0)
    credits_left: float = Field(ge=0)
    scale: float = Field(4.0, gt=0)
