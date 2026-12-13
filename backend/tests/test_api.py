"""End-to-end checks of the API against the demo data (python -m app.seed demo)."""
API = "/api/v1"


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/db").json()["database"] == "connected"


def test_provinces_and_tests_are_seeded(client):
    names = [p["province_name"] for p in client.get(f"{API}/provinces").json()]
    assert "Punjab" in names and len(names) >= 7
    assert any(t["test_name"] == "MDCAT" for t in client.get(f"{API}/tests").json())
    assert client.get(f"{API}/provinces/999999/districts").status_code == 404


def test_universities_search_and_status_label(client):
    rows = client.get(f"{API}/universities", params={"q": "Demo Institute"}).json()
    assert len(rows) == 1 and rows[0]["data_status"] == "VERIFIED"
    assert client.get(f"{API}/universities/{rows[0]['university_id']}").status_code == 200
    assert client.get(f"{API}/universities/999999").status_code == 404


def test_offerings_list_and_detail_carry_status_and_source(client, offering_ids):
    rows = client.get(f"{API}/offerings", params={"level": "MASTERS", "q": "(DEMO)"}).json()
    assert [r["program_name"] for r in rows] == ["MS Computer Science"]
    assert rows[0]["data_status"] == "VERIFIED" and rows[0]["source_url"]
    d = client.get(f"{API}/offerings/{offering_ids['BE Electrical Engineering']}").json()
    assert d["formula"]["data_status"] == "VERIFIED"
    assert sum(c["weight"] for c in d["formula"]["components"]) == 100
    assert d["merit_history"][0]["closing_merit"] == 85 and d["eligibility_rules"] and d["events"]


def test_compare_needs_two_or_three(client, offering_ids):
    ids = list(offering_ids.values())
    assert client.get(f"{API}/offerings/compare", params={"offering_ids": str(ids[0])}).status_code == 422
    r = client.get(f"{API}/offerings/compare", params={"offering_ids": f"{ids[0]},{ids[1]}"})
    assert r.status_code == 200 and len(r.json()) == 2


def test_events_and_university_request_for_guest(client):
    assert client.get(f"{API}/events").json()
    r = client.post(f"{API}/university-requests", json={"university_name": "Some Missing University"})
    assert r.status_code == 201 and r.json()["request_status"] == "PENDING"


def test_cgpa_projection_example(client):
    r = client.post(f"{API}/engine/cgpa-projection", json={"cgpa_now": 3.2, "credits_done": 126,
                                                           "gpa_expected": 3.5, "credits_left": 12}).json()
    assert r["projected_cgpa"] == 3.23 and r["percentage"] == 80.65


PART1_STUDENT = {"level": "UNDERGRADUATE", "group": "Pre-Engineering", "marks": {
    "MATRIC": {"percentage": 90}, "INTERMEDIATE_PART1": {"percentage": 80}}}


def test_required_marks_part2_is_88(client, offering_ids):
    """Worked example 1 of the design document."""
    r = client.post(f"{API}/engine/required-marks",
                    json={"student": PART1_STUDENT, "offering_id": offering_ids["BE Electrical Engineering"]}).json()
    assert r["status"] == "OK" and r["solve_for"] == "INTERMEDIATE_PART2"
    assert r["required_pct"] == 88 and r["feasibility"] == "CHALLENGING"
    assert r["data_status"] == "VERIFIED" and r["source_url"] and "estimates" in r["disclaimer"]
    assert r["eligibility"]["status"] in ("ELIGIBLE", "ELIGIBLE_WITH_CONDITIONS")


def test_chance_with_expected_part2_80_is_low(client, offering_ids):
    student = {**PART1_STUDENT, "marks": {**PART1_STUDENT["marks"],
                                          "INTERMEDIATE_PART2": {"percentage": 80, "status": "EXPECTED"}}}
    r = client.post(f"{API}/engine/chance",
                    json={"student": student, "offering_id": offering_ids["BE Electrical Engineering"]}).json()
    assert r["status"] == "OK" and r["aggregate"] == 81 and r["chance"]["level"] == "LOW"
    assert r["is_estimate"] and r["show_alternatives"]


def test_not_eligible_stops_before_merit(client, offering_ids):
    student = {**PART1_STUDENT, "group": "FA"}
    r = client.post(f"{API}/engine/required-marks",
                    json={"student": student, "offering_id": offering_ids["BE Electrical Engineering"]}).json()
    assert r["status"] == "NOT_ELIGIBLE" and r["eligibility"]["reasons"] and "required_pct" not in r


def test_masters_required_test_score(client, offering_ids):
    """Worked example 2 (about 56.5%; the document rounds a little earlier)."""
    student = {"level": "MASTERS", "marks": {"BACHELOR": {"cgpa": 3.23, "cgpa_scale": 4},
                                             "INTERVIEW": {"percentage": 70, "status": "EXPECTED"}}}
    r = client.post(f"{API}/engine/required-marks",
                    json={"student": student, "offering_id": offering_ids["MS Computer Science"]}).json()
    assert r["status"] == "OK" and r["solve_for"] == "TEST" and r["feasibility"] == "ACHIEVABLE"
    assert abs(r["required_pct"] - 56.6) < 0.3 and r["is_estimate"]
    assert set(r["scenarios"]) == {"optimistic", "expected", "pessimistic"}


def test_two_unknowns_use_the_stated_default_and_say_so(client, offering_ids):
    student = {"level": "UNDERGRADUATE", "group": "Pre-Engineering", "marks": {"MATRIC": {"percentage": 90}}}
    r = client.post(f"{API}/engine/required-marks",
                    json={"student": student, "offering_id": offering_ids["BE Electrical Engineering"]}).json()
    assert r["status"] == "OK" and r["assumed"] == ["INTERMEDIATE_PART2"] or r["assumed"] == ["INTERMEDIATE_PART1"]
    assert r["is_estimate"] and any("Assumed" in n for n in r["notes"])
    none = client.post(f"{API}/engine/required-marks", json={
        "student": {"level": "UNDERGRADUATE", "group": "Pre-Engineering", "marks": {}},
        "offering_id": offering_ids["BE Electrical Engineering"]}).json()
    assert none["status"] == "INCOMPLETE"


def test_unknown_offering_and_bad_input(client):
    body = {"student": PART1_STUDENT, "offering_id": 999999}
    assert client.post(f"{API}/engine/chance", json=body).status_code == 404
    bad = {"student": {"level": "UNDERGRADUATE", "marks": {"MATRIC": {"obtained": 900, "total": 850}}},
           "offering_id": 1}
    assert client.post(f"{API}/engine/chance", json=bad).status_code == 422


def test_eligible_programs_groups(client):
    student = {"level": "UNDERGRADUATE", "group": "FA", "marks": {"INTERMEDIATE": {"percentage": 70}}}
    r = client.post(f"{API}/engine/eligible-programs", json={"student": student, "field_of_study": "Business"}).json()
    names = {x["offering"]["program_name"] for g in r["groups"].values() for x in g}
    assert "BBA" in names
    bba = [x for x in r["groups"]["ELIGIBLE"] if x["offering"]["program_name"] == "BBA"]
    assert bba
    cs = client.post(f"{API}/engine/eligible-programs", json={"student": student, "field_of_study": "Computer"}).json()
    assert any(x["offering"]["program_name"] == "BS Computer Science" for x in cs["groups"]["NOT_ELIGIBLE"])


def test_recommend_groups_and_target_percentage(client):
    student = {"level": "UNDERGRADUATE", "group": "ICS",
               "marks": {"MATRIC": {"percentage": 85}, "INTERMEDIATE": {"percentage": 85}, "TEST": {"percentage": 80}}}
    r = client.post(f"{API}/engine/recommend", json={"student": student}).json()
    placed = {x["offering"]["program_name"]: g for g, items in r["groups"].items() for x in items}
    assert placed.get("BS Computer Science") == "SAFE"
    assert "MS Computer Science" not in placed            # level is respected
    assert r["skipped"]["not_eligible"] >= 1 and r["disclaimer"]
    # Q6: "if I score X%" - every unknown part is assumed to be X
    q6 = client.post(f"{API}/engine/recommend", json={
        "student": {"level": "UNDERGRADUATE", "group": "Pre-Engineering", "marks": {}}, "assume_unknown_pct": 90}).json()
    assert q6["assumed_unknown_pct"] == 90 and sum(q6["counts"].values()) >= 1


def test_register_login_me_and_roles(client, student, admin_headers):
    assert client.get(f"{API}/auth/me", headers=student).json()["role"] == "STUDENT"
    assert client.get(f"{API}/auth/me").status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "admin@test.com", "password": "wrong-pass"}).status_code == 401
    dup = client.post(f"{API}/auth/register", json={"full_name": "X Y", "email": "admin@test.com",
                                                    "password": "Password123"})
    assert dup.status_code == 409
    assert client.post(f"{API}/admin/tests", json={"test_name": "X"}, headers=student).status_code == 403


def test_student_profile_marks_and_engine_input(client, student, offering_ids):
    assert client.put(f"{API}/me/profile", json={"current_level": "UNDERGRADUATE"}, headers=student).status_code == 200
    marks = [{"qualification_type": "MATRIC", "obtained_marks": 900, "total_marks": 1000},
             {"qualification_type": "INTERMEDIATE_PART1", "academic_group": "Pre-Engineering",
              "obtained_marks": 440, "total_marks": 550},
             {"qualification_type": "INTERMEDIATE_PART2", "result_status": "AWAITING"}]
    saved = client.put(f"{API}/me/qualifications", json=marks, headers=student)
    assert saved.status_code == 200 and saved.json()[0]["percentage"] == 90
    inp = client.get(f"{API}/me/engine-input", headers=student).json()
    assert inp["group"] == "Pre-Engineering" and inp["marks"]["INTERMEDIATE_PART1"]["percentage"] == 80
    r = client.post(f"{API}/engine/required-marks", headers=student,
                    json={"student": inp, "offering_id": offering_ids["BE Electrical Engineering"]}).json()
    assert r["required_pct"] == 88                       # saved marks give the same answer as typed marks
    history = client.get(f"{API}/me/calculations", headers=student).json()
    assert history and history[0]["calculation_type"] == "REQUIRED_MARKS"
    dup = [{"qualification_type": "MATRIC"}, {"qualification_type": "MATRIC"}]
    assert client.put(f"{API}/me/qualifications", json=dup, headers=student).status_code == 422


def test_guest_calculations_are_not_saved(client, student, offering_ids):
    before = len(client.get(f"{API}/me/calculations", headers=student).json())
    client.post(f"{API}/engine/chance", json={"student": PART1_STUDENT, "assume_unknown_pct": 80,
                                              "offering_id": offering_ids["BE Electrical Engineering"]})
    assert len(client.get(f"{API}/me/calculations", headers=student).json()) == before


def test_shortlist_rules(client, student, offering_ids):
    oid = offering_ids["BBA"]
    cycle_id = client.get(f"{API}/offerings/{oid}").json()["cycle"]["cycle_id"]
    other_cycle = client.get(f"{API}/offerings/{offering_ids['BS Computer Science']}").json()["cycle"]["cycle_id"]
    ok = client.post(f"{API}/me/shortlist", json={"offering_id": oid, "cycle_id": cycle_id}, headers=student)
    assert ok.status_code == 201
    dup = client.post(f"{API}/me/shortlist", json={"offering_id": oid, "cycle_id": cycle_id}, headers=student)
    assert dup.status_code == 409
    wrong = client.post(f"{API}/me/shortlist", json={"offering_id": oid, "cycle_id": other_cycle}, headers=student)
    assert wrong.status_code == 409 and "fk_shortlist_cycle_offering" in wrong.json()["constraint"]
    items = client.get(f"{API}/me/shortlist", headers=student).json()
    assert len(items) == 1 and items[0]["offering"]["program_name"] == "BBA"
    assert client.delete(f"{API}/me/shortlist/{items[0]['shortlist_id']}", headers=student).status_code == 204
    assert client.get(f"{API}/me/shortlist", headers=student).json() == []


def test_admin_builds_and_verifies_a_formula(client, admin_headers):
    """The whole data-entry flow: university -> program -> offering -> cycle -> formula -> verify."""
    import uuid
    tag = uuid.uuid4().hex[:6]
    h = admin_headers
    uni = client.post(f"{API}/admin/universities", headers=h, json={"university_name": f"Test Uni {tag}"}).json()["id"]
    prog = client.post(f"{API}/admin/programs", headers=h, json={"program_name": f"BS Test {tag}",
                                                                  "academic_level": "UNDERGRADUATE"}).json()["id"]
    off = client.post(f"{API}/admin/offerings", headers=h, json={"university_id": uni, "program_id": prog}).json()["id"]
    dup = client.post(f"{API}/admin/offerings", headers=h, json={"university_id": uni, "program_id": prog})
    assert dup.status_code == 409                                         # NULLS NOT DISTINCT fix
    cyc = client.post(f"{API}/admin/cycles", headers=h, json={"offering_id": off, "cycle_name": "Fall",
                                                              "admission_year": 2026}).json()["id"]
    formula = {"offering_id": off, "cycle_id": cyc, "model_type": "WEIGHTED", "source_url": "https://x.edu.pk/p.pdf",
               "components": [{"source_type": "MATRIC", "weight": 30}, {"source_type": "TEST", "weight": 50}]}
    saved = client.put(f"{API}/admin/formulas", headers=h, json=formula).json()
    assert saved["data_status"] == "DRAFT" and saved["weights_total"] == 80 and not saved["ready_to_verify"]
    bad = client.post(f"{API}/admin/formulas/{saved['formula_id']}/verify", headers=h)
    assert bad.status_code == 422 and "100" in bad.json()["detail"]       # database rule: weights must be 100
    formula["components"][0]["weight"] = 50
    saved = client.put(f"{API}/admin/formulas", headers=h, json=formula).json()
    assert saved["ready_to_verify"]
    assert client.post(f"{API}/admin/formulas/{saved['formula_id']}/verify", headers=h).json()["data_status"] == "VERIFIED"
    d = client.get(f"{API}/offerings/{off}").json()
    assert d["formula"]["data_status"] == "VERIFIED"
    # editing a verified formula sends it back to DRAFT, and drafts are never used by the engine
    client.put(f"{API}/admin/formulas", headers=h, json=formula)
    assert client.get(f"{API}/offerings/{off}").json()["formula"]["data_status"] == "DRAFT"
    r = client.post(f"{API}/engine/chance", json={"student": {"level": "UNDERGRADUATE", "marks": {
        "MATRIC": {"percentage": 80}, "TEST": {"percentage": 80}}}, "offering_id": off}).json()
    assert r["status"] == "CALCULATION_NOT_AVAILABLE"
    assert client.patch(f"{API}/admin/universities/{uni}", headers=h, json={"data_status": "PARTIAL"}).status_code == 200


def test_admin_requests_queue(client, admin_headers):
    client.post(f"{API}/university-requests", json={"university_name": "Queue Test University"})
    rows = client.get(f"{API}/admin/university-requests", headers=admin_headers, params={"status": "PENDING"}).json()
    assert any(r["university_name"] == "Queue Test University" for r in rows)
    rid = rows[0]["request_id"]
    r = client.patch(f"{API}/admin/university-requests/{rid}", headers=admin_headers,
                     json={"request_status": "IN_PROGRESS"})
    assert r.status_code == 200
