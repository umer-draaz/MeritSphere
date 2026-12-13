"""What the public catalog endpoints return."""
from datetime import date

from pydantic import BaseModel, ConfigDict


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProvinceOut(ORM):
    province_id: int
    province_name: str


class DistrictOut(ORM):
    district_id: int
    province_id: int
    district_name: str


class UniversityOut(ORM):
    university_id: int
    university_name: str
    abbreviation: str | None = None
    sector: str | None = None
    province_id: int | None = None
    district_id: int | None = None
    website_url: str | None = None
    recognition_status: str | None = None
    data_status: str
    description: str | None = None


class ProgramOut(ORM):
    program_id: int
    program_name: str
    academic_level: str
    degree_type: str | None = None
    field_of_study: str | None = None
    duration_years: float | None = None


class TestOut(ORM):
    test_id: int
    test_name: str
    test_category: str | None = None
    conducting_body: str | None = None
    validity_period: int | None = None
    official_url: str | None = None


class CycleOut(BaseModel):
    cycle_id: int
    cycle_name: str
    admission_year: int
    application_start_date: date | None = None
    application_end_date: date | None = None
    cycle_status: str


class OfferingSummary(BaseModel):
    offering_id: int
    university_id: int
    university_name: str
    university_status: str
    sector: str | None = None
    province_id: int | None = None
    program_id: int
    program_name: str
    academic_level: str
    field_of_study: str | None = None
    duration_years: float | None = None
    semester_type: str | None = None
    campus_name: str | None = None
    cycle: CycleOut | None = None
    fee: float | None = None
    data_status: str                 # VERIFIED | PARTIAL | BASIC  (shown on every card)
    formula_status: str | None = None
    source_url: str | None = None


class OfferingDetail(OfferingSummary):
    eligibility_rules: list[dict] = []
    test_requirements: list[dict] = []
    merit_history: list[dict] = []
    formula: dict | None = None
    events: list[dict] = []


class UniversityRequestIn(BaseModel):
    university_name: str
    requested_program: str | None = None
