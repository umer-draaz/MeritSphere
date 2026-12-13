from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProfileIn(BaseModel):
    date_of_birth: date | None = None
    gender: str | None = Field(None, max_length=20)
    domicile_province_id: int | None = None
    domicile_district_id: int | None = None
    current_level: Literal["UNDERGRADUATE", "MASTERS"] | None = None


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)
    profile_id: int


class QualificationIn(BaseModel):
    qualification_type: Literal["MATRIC", "INTERMEDIATE", "INTERMEDIATE_PART1", "INTERMEDIATE_PART2",
                                "BACHELOR", "A_LEVELS", "DAE", "OTHER"]
    academic_group: str | None = None
    major_field: str | None = None
    result_status: Literal["FINAL", "EXPECTED", "AWAITING"] = "FINAL"
    passing_year: int | None = None
    obtained_marks: float | None = Field(None, ge=0)
    total_marks: float | None = Field(None, gt=0)
    cgpa: float | None = Field(None, ge=0)
    cgpa_scale: float | None = Field(None, gt=0)

    @model_validator(mode="after")
    def _check(self):
        if None not in (self.obtained_marks, self.total_marks) and self.obtained_marks > self.total_marks:
            raise ValueError("obtained_marks cannot be greater than total_marks")
        if None not in (self.cgpa, self.cgpa_scale) and self.cgpa > self.cgpa_scale:
            raise ValueError("cgpa cannot be greater than cgpa_scale")
        return self


class QualificationOut(QualificationIn):
    qualification_id: int
    percentage: float | None = None


class ShortlistIn(BaseModel):
    offering_id: int
    cycle_id: int | None = None
    notes: str | None = None


class ShortlistOut(BaseModel):
    shortlist_id: int
    added_at: datetime
    notes: str | None = None
    offering: dict | None = None
