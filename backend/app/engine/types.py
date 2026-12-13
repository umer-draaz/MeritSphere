"""Plain data classes for the calculation engine. No database or web code here."""
from dataclasses import dataclass, field

FINAL, EXPECTED, UNKNOWN, ASSUMED = "FINAL", "EXPECTED", "UNKNOWN", "ASSUMED"


@dataclass
class Mark:
    """One student mark as a percentage, with its state (Final / Expected / Unknown)."""
    pct: float | None = None
    status: str = FINAL

    @property
    def known(self) -> bool:
        return self.pct is not None and self.status != UNKNOWN


@dataclass
class Component:
    """One weighted part of a merit formula (weight is in percent, e.g. 40)."""
    source_type: str
    weight: float
    minimum_pct: float | None = None


@dataclass
class Bonus:
    bonus_type: str
    marks: float
    cap: float | None = None


@dataclass
class Formula:
    model_type: str
    components: list[Component]
    bonuses: list[Bonus] = field(default_factory=list)
    minimum_overall_pct: float | None = None
    formula_id: int | None = None


@dataclass
class Line:
    """One row of the breakdown table."""
    source_type: str
    weight: float
    pct: float | None
    points: float | None
    status: str


@dataclass
class Aggregate:
    total: float | None          # base points + bonus (None when something is missing)
    base: float | None
    bonus: float
    lines: list[Line]
    missing: list[str]
    is_estimate: bool
    failed_minimums: list[str]
    assumed: list[str]
