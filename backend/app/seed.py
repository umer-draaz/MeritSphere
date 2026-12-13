"""Loads starting data. Safe to run more than once.

  python -m app.seed base                                  provinces and entry tests
  python -m app.seed admin --email a@b.com --password ...  creates an ADMIN user
  python -m app.seed demo                                  3 DEMO universities (fake data, for testing only)
"""
import argparse
import csv
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database import SessionLocal
from app.models import (AdmissionCycle, AdmissionEvent, District, EligibilityRule, MeritBonusRule, MeritComponent,
                        MeritFormula, MeritHistory, Program, ProgramFee, ProgramOffering, ProgramTestRequirement,
                        Province, Test, University, User)

PROVINCES = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad Capital Territory",
             "Azad Jammu and Kashmir", "Gilgit-Baltistan"]
TESTS = [("MDCAT", "NATIONAL", "PMDC / provincial bodies"), ("ECAT", "NATIONAL", "UET Lahore"),
         ("NAT", "NATIONAL", "NTS"), ("GAT General", "NATIONAL", "NTS"), ("GAT Subject", "NATIONAL", "NTS"),
         ("GRE", "INTERNATIONAL", "ETS"), ("University Entry Test", "UNIVERSITY", "The university itself")]


def seed_base(db: Session) -> None:
    for name in PROVINCES:
        db.execute(insert(Province).values(province_name=name).on_conflict_do_nothing(index_elements=["province_name"]))
    for name, category, body in TESTS:
        db.execute(insert(Test).values(test_name=name, test_category=category, conducting_body=body)
                   .on_conflict_do_nothing(index_elements=["test_name"]))
    districts_csv = Path(__file__).resolve().parent.parent / "db" / "districts.csv"   # optional: province_name,district_name
    if districts_csv.exists():
        ids = {p.province_name: p.province_id for p in db.scalars(select(Province))}
        existing = {(d.province_id, d.district_name) for d in db.scalars(select(District))}
        with districts_csv.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                key = (ids.get(row["province_name"]), row["district_name"])
                if key[0] and key not in existing:
                    db.add(District(province_id=key[0], district_name=key[1]))
    db.commit()


def seed_admin(db: Session, email: str, password: str, full_name: str = "Administrator") -> None:
    if db.scalars(select(User).where(User.email == email.lower())).first():
        print("User already exists:", email)
        return
    db.add(User(full_name=full_name, email=email.lower(), password_hash=hash_password(password), role="ADMIN"))
    db.commit()
    print("Admin created:", email)


# ---- DEMO DATA: invented numbers for testing the flow. Not real universities, not real merit. -------------
DEMO = [
    {"name": "Demo University of Science (DEMO)", "abbr": "DUS", "sector": "PUBLIC", "province": "Punjab", "offerings": [
        {"program": "BS Computer Science", "level": "UNDERGRADUATE", "field": "Computer Science", "years": 4,
         "rule": ("ICS, Pre-Engineering", 60), "test": "University Entry Test",
         "components": [("MATRIC", 10, None), ("INTERMEDIATE", 40, None), ("TEST", 50, 40)],
         "history": {2023: 70.1, 2024: 72.4, 2025: 74.0}, "fee": (95000, 15000), "bonus": [("HAFIZ", 5, 5)]},
        {"program": "BS Software Engineering", "level": "UNDERGRADUATE", "field": "Software Engineering", "years": 4,
         "rule": ("ICS, Pre-Engineering", 60), "test": "University Entry Test",
         "components": [("MATRIC", 10, None), ("INTERMEDIATE", 50, None), ("TEST", 40, 35)],
         "history": {2023: 68.0, 2024: 70.2, 2025: 71.0}, "fee": (90000, 15000), "bonus": []}]},
    {"name": "Demo Institute of Engineering (DEMO)", "abbr": "DIE", "sector": "PRIVATE", "province": "Sindh", "offerings": [
        {"program": "BE Electrical Engineering", "level": "UNDERGRADUATE", "field": "Electrical Engineering",
         "years": 4, "rule": ("Pre-Engineering", 60), "test": None,
         "components": [("MATRIC", 10, None), ("INTERMEDIATE_PART1", 40, None), ("INTERMEDIATE_PART2", 50, None)],
         "history": {2025: 85.0}, "fee": (140000, 20000), "bonus": []},
        {"program": "BBA", "level": "UNDERGRADUATE", "field": "Business", "years": 4,
         "rule": (None, 50), "test": None, "components": [("MATRIC", 20, None), ("INTERMEDIATE", 80, None)],
         "history": {2023: 62.0, 2024: 63.0, 2025: 64.0}, "fee": (120000, 20000), "bonus": []}]},
    {"name": "Demo Graduate University (DEMO)", "abbr": "DGU", "sector": "PUBLIC", "province": "Islamabad Capital Territory",
     "offerings": [
        {"program": "MS Computer Science", "level": "MASTERS", "field": "Computer Science", "years": 2,
         "rule": (None, 50), "test": "GAT General",
         "components": [("BACHELOR", 50, None), ("TEST", 40, 50), ("INTERVIEW", 10, None)],
         "history": {2025: 70.0}, "fee": (80000, 10000), "bonus": []}]},
]


def seed_demo(db: Session) -> None:
    seed_base(db)
    reviewer = db.scalars(select(User).where(User.email == "demo-reviewer@meritsphere.local")).first()
    if reviewer is None:
        reviewer = User(full_name="Demo Reviewer", email="demo-reviewer@meritsphere.local",
                        password_hash=hash_password("not-a-real-login-" + str(datetime.now().timestamp())),
                        role="REVIEWER")
        db.add(reviewer)
        db.flush()
    provinces = {p.province_name: p.province_id for p in db.scalars(select(Province))}
    tests = {t.test_name: t.test_id for t in db.scalars(select(Test))}
    for u in DEMO:
        if db.scalars(select(University).where(University.university_name == u["name"])).first():
            continue
        uni = University(university_name=u["name"], abbreviation=u["abbr"], sector=u["sector"],
                         province_id=provinces[u["province"]], data_status="VERIFIED",
                         description="DEMO DATA with invented numbers. Not a real university.")
        db.add(uni)
        db.flush()
        for o in u["offerings"]:
            prog = Program(program_name=o["program"], academic_level=o["level"], field_of_study=o["field"],
                           duration_years=o["years"], degree_type="DEMO")
            db.add(prog)
            db.flush()
            off = ProgramOffering(university_id=uni.university_id, program_id=prog.program_id)
            db.add(off)
            db.flush()
            cycle = AdmissionCycle(offering_id=off.offering_id, cycle_name="Fall", admission_year=2026,
                                   cycle_status="OPEN", application_start_date=date(2026, 7, 1),
                                   application_end_date=date(2026, 8, 15))
            db.add(cycle)
            db.flush()
            group, min_pct = o["rule"]
            db.add(EligibilityRule(offering_id=off.offering_id, qualification_group=group, minimum_percentage=min_pct))
            if o["test"]:
                db.add(ProgramTestRequirement(offering_id=off.offering_id, test_id=tests[o["test"]], is_required=True))
            for year, merit in o["history"].items():
                db.add(MeritHistory(offering_id=off.offering_id, admission_year=year, seat_type="OPEN",
                                    closing_merit=merit, source_url="https://example.edu.pk/demo-merit-list"))
            db.add(ProgramFee(cycle_id=cycle.cycle_id, semester_fee=o["fee"][0], admission_fee=o["fee"][1]))
            db.add(AdmissionEvent(cycle_id=cycle.cycle_id, event_title="Application deadline", event_type="DEADLINE",
                                  event_date=date(2026, 8, 15)))
            formula = MeritFormula(offering_id=off.offering_id, cycle_id=cycle.cycle_id, seat_type="OPEN",
                                   formula_name=f"{o['program']} (DEMO)", model_type="WEIGHTED",
                                   source_url="https://example.edu.pk/demo-prospectus.pdf", data_status="DRAFT")
            db.add(formula)
            db.flush()
            for order, (source, weight, minimum) in enumerate(o["components"], 1):
                db.add(MeritComponent(formula_id=formula.formula_id, source_type=source, weight=weight,
                                      minimum_percentage=minimum, display_order=order,
                                      test_id=tests.get(o["test"]) if source == "TEST" else None))
            for bonus_type, marks, cap in o["bonus"]:
                db.add(MeritBonusRule(formula_id=formula.formula_id, bonus_type=bonus_type, bonus_marks=marks,
                                      maximum_bonus=cap))
            db.flush()
            formula.data_status = "VERIFIED"
            formula.verified_by_user_id = reviewer.user_id
            formula.verified_at = datetime.now()
    db.commit()
    print("Demo data ready.")


def main() -> None:
    parser = argparse.ArgumentParser(description="MeritSphere seed data")
    parser.add_argument("what", choices=["base", "admin", "demo"])
    parser.add_argument("--email")
    parser.add_argument("--password")
    parser.add_argument("--name", default="Administrator")
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.what == "base":
            seed_base(db)
            print("Provinces and tests ready.")
        elif args.what == "demo":
            seed_demo(db)
        else:
            if not args.email or not args.password:
                parser.error("admin needs --email and --password")
            seed_admin(db, args.email, args.password, args.name)


if __name__ == "__main__":
    main()
