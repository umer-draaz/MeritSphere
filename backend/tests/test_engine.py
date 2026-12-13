"""Engine tests: pure functions, no database needed. Uses the worked examples from the design document."""
import pytest

from app.engine.cgpa import cgpa_to_percentage, project_cgpa
from app.engine.chance import assess, baseline, level_for_gap
from app.engine.eligibility import CONDITIONAL, ELIGIBLE, NOT_ELIGIBLE, Rule, RequiredTest, check_eligibility
from app.engine.merit import compute_aggregate, resolve_mark, solve_required
from app.engine.types import Bonus, Component, Formula, Mark

UG = Formula("WEIGHTED", [Component("MATRIC", 10), Component("INTERMEDIATE_PART1", 40),
                          Component("INTERMEDIATE_PART2", 50)])
MS = Formula("WEIGHTED", [Component("BACHELOR", 50), Component("TEST", 40), Component("INTERVIEW", 10)])


def test_required_part2_is_88_and_challenging():
    marks = {"MATRIC": Mark(90), "INTERMEDIATE_PART1": Mark(80)}
    r = solve_required(UG, marks, 85, "INTERMEDIATE_PART2")
    assert r.status == "OK"
    assert r.points_known == 41 and r.points_needed == 44
    assert r.required_pct == 88 and r.feasibility == "CHALLENGING"


def test_masters_required_test_is_about_56_5():
    marks = {"BACHELOR": Mark(80.7), "INTERVIEW": Mark(70, "EXPECTED")}
    r = solve_required(MS, marks, 70, "TEST")
    # The design document rounds 40.35 points up to 40.4 before dividing and shows 56.5%;
    # the engine keeps full precision, so it gives 56.6%. Same answer, less rounding.
    assert r.required_pct == pytest.approx(56.5, abs=0.15)
    assert r.feasibility == "ACHIEVABLE" and r.is_estimate


def test_cgpa_projection_example():
    final = project_cgpa(3.20, 126, 3.50, 12)
    assert final == pytest.approx(3.226, abs=0.001)
    assert cgpa_to_percentage(final, 4) == pytest.approx(80.7, abs=0.06)


def test_expected_part2_80_gives_81_and_low_chance():
    marks = {"MATRIC": Mark(90), "INTERMEDIATE_PART1": Mark(80), "INTERMEDIATE_PART2": Mark(80, "EXPECTED")}
    agg = compute_aggregate(UG, marks)
    assert agg.total == 81 and agg.is_estimate
    assert assess(agg.total, [(2025, 85)]).level == "LOW"          # 4 below
    assert assess(agg.total, [(2025, 78)]).level == "HIGH"         # 3 above


def test_chance_boundaries_with_default_tolerance():
    assert level_for_gap(3, 3) == "HIGH" and level_for_gap(2.99, 3) == "MEDIUM"
    assert level_for_gap(-3, 3) == "MEDIUM" and level_for_gap(-3.01, 3) == "LOW"
    assert level_for_gap(-8, 3) == "LOW" and level_for_gap(-8.01, 3) == "VERY_LOW"


def test_no_history_means_no_chance_level():
    assert assess(80, []).level == "INSUFFICIENT_DATA"


def test_baseline_favours_recent_years():
    assert baseline([(2023, 70), (2024, 72), (2025, 76)]) == pytest.approx((3 * 76 + 2 * 72 + 70) / 6)


def test_two_unknowns_need_an_assumption():
    marks = {"MATRIC": Mark(90)}
    assert solve_required(UG, marks, 85, "INTERMEDIATE_PART2").status == "INCOMPLETE"
    r = solve_required(UG, marks, 85, "INTERMEDIATE_PART2", assume_unknown_pct=80)
    assert r.status == "OK" and r.assumed == ["INTERMEDIATE_PART1"] and r.is_estimate
    assert r.required_pct == pytest.approx((85 - 9 - 32) * 100 / 50)


def test_unknown_marks_make_aggregate_incomplete():
    agg = compute_aggregate(UG, {"MATRIC": Mark(90)})
    assert agg.total is None and agg.missing == ["INTERMEDIATE_PART1", "INTERMEDIATE_PART2"]


def test_zero_weight_is_rejected_not_divided_by():
    f = Formula("WEIGHTED", [Component("MATRIC", 100), Component("TEST", 0)])
    assert solve_required(f, {"MATRIC": Mark(80)}, 80, "TEST").status == "INVALID"


def test_component_minimum_and_bonus():
    f = Formula("WEIGHTED_WITH_MINIMUMS", [Component("MATRIC", 40), Component("TEST", 60, minimum_pct=50)],
                bonuses=[Bonus("HAFIZ", 20, cap=5)])
    agg = compute_aggregate(f, {"MATRIC": Mark(80), "TEST": Mark(40)}, claimed_bonuses=["hafiz"])
    assert agg.failed_minimums and agg.bonus == 5 and agg.total == pytest.approx(32 + 24 + 5)


def test_required_never_below_component_minimum():
    f = Formula("WEIGHTED_WITH_MINIMUMS", [Component("MATRIC", 50), Component("TEST", 50, minimum_pct=40)])
    r = solve_required(f, {"MATRIC": Mark(90)}, 50, "TEST")
    assert r.required_pct == 10 and r.effective_pct == 40


def test_combined_intermediate_is_built_from_parts():
    m = resolve_mark("INTERMEDIATE", {"INTERMEDIATE_PART1": Mark(80), "INTERMEDIATE_PART2": Mark(90)})
    assert m.pct == 85 and m.status == "FINAL"
    one = resolve_mark("INTERMEDIATE", {"INTERMEDIATE_PART1": Mark(80)})
    assert one.pct == 80 and one.status == "EXPECTED"


def test_eligibility_group_minimum_and_test():
    rules = [Rule("ICS, Pre-Engineering", 60)]
    tests = [RequiredTest("NAT", True)]
    marks = {"INTERMEDIATE": Mark(72)}
    ok = check_eligibility(rules, tests, "UNDERGRADUATE", "ICS", marks, has_test=True)
    assert ok.status == ELIGIBLE
    need_test = check_eligibility(rules, tests, "UNDERGRADUATE", "ICS", marks, has_test=False)
    assert need_test.status == CONDITIONAL and "NAT" in need_test.conditions[0]
    wrong = check_eligibility(rules, tests, "UNDERGRADUATE", "FA", marks, has_test=True)
    assert wrong.status == NOT_ELIGIBLE
    low = check_eligibility(rules, [], "UNDERGRADUATE", "ICS", {"INTERMEDIATE": Mark(55)}, has_test=True)
    assert low.status == NOT_ELIGIBLE


def test_alternative_rules_any_one_is_enough():
    rules = [Rule("ICS", 70), Rule("Pre-Engineering", 60)]
    res = check_eligibility(rules, [], "UNDERGRADUATE", "Pre-Engineering", {"INTERMEDIATE": Mark(65)}, True)
    assert res.status == ELIGIBLE


def test_no_rules_is_never_a_confident_yes():
    assert check_eligibility([], [], "UNDERGRADUATE", None, {}, False).status == CONDITIONAL
