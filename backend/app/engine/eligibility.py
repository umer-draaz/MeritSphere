"""Eligibility is checked before merit: a background that is not accepted cannot be fixed by marks."""
import re
from dataclasses import dataclass, field

from .merit import resolve_mark
from .types import FINAL, Mark

ELIGIBLE, CONDITIONAL, NOT_ELIGIBLE = "ELIGIBLE", "ELIGIBLE_WITH_CONDITIONS", "NOT_ELIGIBLE"


@dataclass
class Rule:
    qualification_group: str | None = None     # e.g. "ICS, Pre-Engineering"
    minimum_percentage: float | None = None
    required_subjects: str | None = None
    additional_requirements: str | None = None


@dataclass
class RequiredTest:
    test_name: str
    is_required: bool = False
    minimum_score: float | None = None


@dataclass
class Eligibility:
    status: str
    reasons: list[str] = field(default_factory=list)      # why NOT eligible
    conditions: list[str] = field(default_factory=list)   # things to confirm


def _academic_mark(level: str, marks: dict[str, Mark]) -> tuple[Mark, str]:
    if level == "MASTERS":
        return resolve_mark("BACHELOR", marks), "Bachelor's"
    return resolve_mark("INTERMEDIATE", marks), "Intermediate"


def _check_rule(rule: Rule, level: str, group: str | None, marks: dict[str, Mark]) -> Eligibility:
    reasons: list[str] = []
    conditions: list[str] = []
    if rule.qualification_group:
        allowed = {g.strip().lower() for g in re.split(r"[,/|;]", rule.qualification_group) if g.strip()}
        if not group:
            conditions.append(f"Accepted groups: {rule.qualification_group}. Add your group to confirm.")
        elif group.strip().lower() not in allowed:
            reasons.append(f"Your group ({group}) is not accepted. Accepted: {rule.qualification_group}.")
    if rule.minimum_percentage is not None:
        mark, label = _academic_mark(level, marks)
        need = f"{rule.minimum_percentage:g}%"
        if not mark.known:
            conditions.append(f"Minimum {need} in {label} is required; your result is not available yet.")
        elif mark.pct < rule.minimum_percentage:
            reasons.append(f"Minimum {need} in {label} is required; you have {mark.pct:g}%.")
        elif mark.status != FINAL:
            conditions.append(f"Minimum {need} in {label} is required; checked against an expected result.")
    if rule.required_subjects:
        conditions.append(f"Required subjects: {rule.required_subjects}.")
    if rule.additional_requirements:
        conditions.append(rule.additional_requirements)
    status = NOT_ELIGIBLE if reasons else CONDITIONAL if conditions else ELIGIBLE
    return Eligibility(status, reasons, conditions)


def check_eligibility(rules: list[Rule], tests: list[RequiredTest], level: str, group: str | None,
                      marks: dict[str, Mark], has_test: bool,
                      failed_minimums: list[str] | None = None) -> Eligibility:
    """Several rules are alternative routes: passing any one of them is enough."""
    if not rules:
        reasons: list[str] = []
        conditions = ["No eligibility rules are recorded yet. Confirm with the official prospectus."]
    else:
        results = [_check_rule(r, level, group, marks) for r in rules]
        passed = [r for r in results if r.status == ELIGIBLE]
        conditional = sorted((r for r in results if r.status == CONDITIONAL), key=lambda r: len(r.conditions))
        if passed:
            reasons, conditions = [], []
        elif conditional:
            reasons, conditions = [], list(conditional[0].conditions)
        else:
            reasons = list(dict.fromkeys(x for r in results for x in r.reasons))
            conditions = []
    for t in tests:
        if t.is_required and not has_test:
            conditions.append(f"Requires {t.test_name}.")
    reasons = reasons + list(failed_minimums or [])
    status = NOT_ELIGIBLE if reasons else CONDITIONAL if conditions else ELIGIBLE
    return Eligibility(status, reasons, conditions)
