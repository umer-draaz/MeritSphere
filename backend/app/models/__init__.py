"""Importing this package registers every model with SQLAlchemy."""
from app.models.admissions import (AdmissionCycle, AdmissionEvent, EligibilityRule, MeritHistory, ProgramFee,
                                   ProgramTestRequirement, Test, UniversityRequest)
from app.models.geo import District, Province
from app.models.merit import MeritBonusRule, MeritComponent, MeritFormula, MeritStage
from app.models.student import AdmissionCalculation, CalculationInput, CalculationResult, Shortlist
from app.models.universities import Campus, Program, ProgramOffering, University
from app.models.users import AcademicResult, AuditLog, Qualification, StudentProfile, User

__all__ = [n for n in dir() if n[0].isupper()]
