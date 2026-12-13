"""Inputs for admin / data-manager endpoints."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Level = Literal["UNDERGRADUATE", "MASTERS"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UniversityIn(Strict):
    university_name: str = Field(min_length=2, max_length=200)
    abbreviation: str | None = None
    sector: Literal["PUBLIC", "PRIVATE"] | None = None
    province_id: int | None = None
    district_id: int | None = None
    website_url: str | None = None
    recognition_status: str | None = None
    data_status: Literal["UNVERIFIED", "PARTIAL", "VERIFIED"] = "UNVERIFIED"
    description: str | None = None


class UniversityPatch(Strict):
    university_name: str | None = None
    abbreviation: str | None = None
    sector: Literal["PUBLIC", "PRIVATE"] | None = None
    province_id: int | None = None
    district_id: int | None = None
    website_url: str | None = None
    recognition_status: str | None = None
    data_status: Literal["UNVERIFIED", "PARTIAL", "VERIFIED"] | None = None
    description: str | None = None


class ProgramIn(Strict):
    program_name: str
    academic_level: Level
    degree_type: str | None = None
    field_of_study: str | None = None
    duration_years: float | None = Field(None, gt=0)
    description: str | None = None


class OfferingIn(Strict):
    university_id: int
    program_id: int
    campus_id: int | None = None
    department: str | None = None
    semester_type: str | None = None
    study_mode: str | None = None


class CycleIn(Strict):
    offering_id: int
    cycle_name: str
    admission_year: int
    application_start_date: date | None = None
    application_end_date: date | None = None
    cycle_status: Literal["UPCOMING", "OPEN", "CLOSED", "CANCELLED"] = "UPCOMING"


class EligibilityIn(Strict):
    offering_id: int
    cycle_id: int | None = None
    qualification_group: str | None = None
    minimum_percentage: float | None = Field(None, ge=0, le=100)
    required_subjects: str | None = None
    additional_requirements: str | None = None


class TestIn(Strict):
    test_name: str
    test_category: str | None = None
    conducting_body: str | None = None
    description: str | None = None
    validity_period: int | None = Field(None, ge=0)
    official_url: str | None = None


class TestRequirementIn(Strict):
    offering_id: int
    cycle_id: int | None = None
    test_id: int
    is_required: bool = False
    minimum_score: float | None = Field(None, ge=0)
    validity_months: int | None = Field(None, ge=0)


class MeritHistoryIn(Strict):
    offering_id: int
    admission_year: int
    quota_category: str | None = None
    seat_type: str | None = "OPEN"
    closing_merit: float = Field(ge=0, le=100)
    source_url: str | None = None


class FeeIn(Strict):
    cycle_id: int
    semester_fee: float | None = Field(None, ge=0)
    admission_fee: float | None = Field(None, ge=0)
    other_charges: float = Field(0, ge=0)


class EventIn(Strict):
    cycle_id: int
    event_title: str
    event_type: str | None = None
    event_date: date | None = None
    description: str | None = None
    official_url: str | None = None


class ComponentIn(Strict):
    source_type: Literal["MATRIC", "INTERMEDIATE", "INTERMEDIATE_PART1", "INTERMEDIATE_PART2", "BACHELOR",
                         "TEST", "INTERVIEW", "OTHER"]
    test_id: int | None = None
    component_label: str | None = None
    weight: float = Field(ge=0, le=100)
    maximum_marks: float | None = Field(None, gt=0)
    minimum_percentage: float | None = Field(None, ge=0, le=100)
    normalisation_method: Literal["MARKS_OVER_TOTAL", "CGPA_OVER_SCALE", "LOOKUP_TABLE"] = "MARKS_OVER_TOTAL"
    normalisation_note: str | None = None
    display_order: int = 1


class BonusIn(Strict):
    bonus_type: str
    description: str | None = None
    bonus_marks: float = Field(ge=0)
    bonus_unit: Literal["POINTS", "PERCENT"] = "POINTS"
    maximum_bonus: float | None = Field(None, ge=0)
    condition_text: str | None = None


class StageIn(Strict):
    stage_order: int = Field(gt=0)
    stage_type: Literal["TEST", "MERIT_LIST", "INTERVIEW", "FINAL_LIST", "OTHER"]
    stage_name: str | None = None
    description: str | None = None
    is_calculable: bool = False


class FormulaIn(Strict):
    """A whole formula in one request. Saving it always sets the status back to DRAFT."""
    offering_id: int
    cycle_id: int
    seat_type: str | None = "OPEN"
    formula_name: str | None = None
    model_type: Literal["WEIGHTED", "TEST_ONLY", "WEIGHTED_WITH_MINIMUMS", "MULTI_STAGE", "TEXT_ONLY"] = "WEIGHTED"
    minimum_overall_percentage: float | None = Field(None, ge=0, le=100)
    formula_text: str | None = None
    source_url: str | None = None
    components: list[ComponentIn] = []
    bonus_rules: list[BonusIn] = []
    stages: list[StageIn] = []


class RequestPatch(Strict):
    request_status: Literal["PENDING", "IN_PROGRESS", "COMPLETED", "REJECTED"]
