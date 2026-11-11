-- =====================================================================
-- MERITSPHERE DATABASE SCHEMA (v2)
-- PostgreSQL 15 or newer (uses UNIQUE NULLS NOT DISTINCT and
-- ON DELETE SET NULL (column_list)).
--
-- CHANGES FROM THE FIRST CONSOLIDATED SCHEMA
--   1. Valid SQL file (straight quotes, -- comments).
--   2. UNIQUE NULLS NOT DISTINCT on programs, program_offerings,
--      shortlists and comparison_items (no hidden duplicates).
--   3. cycle_id is tied to its offering with a two-column foreign key
--      in shortlists, comparison_items, calculation_results and
--      scholarships.
--   4. NEW generic merit formula tables (section 11):
--        merit_formulas      one formula per program offering + cycle
--        merit_components    weighted parts (Matric, Part 1, test ...)
--        merit_bonus_rules   bonus marks (Hafiz, sports ...)
--        merit_stages        ordered steps of multi-stage admissions
--      No formula is hard-coded. Scraped values are stored as rows and
--      published once a reviewer verifies them.
--
-- NOTES
--   * Run this script in a new, empty database.
--   * Guest calculations are processed temporarily and are not stored.
--   * scraped_records is a staging table; validated data is published
--     into the main tables by the application.
-- =====================================================================


-- =====================================================================
-- 1. GEOGRAPHICAL INFORMATION
-- =====================================================================

CREATE TABLE provinces (
    province_id    SERIAL PRIMARY KEY,
    province_name  VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE districts (
    district_id    SERIAL PRIMARY KEY,
    province_id    INT NOT NULL
        REFERENCES provinces(province_id) ON DELETE RESTRICT,
    district_name  VARCHAR(100) NOT NULL,

    CONSTRAINT uq_district_province
        UNIQUE (province_id, district_name),

    CONSTRAINT uq_district_province_pair
        UNIQUE (district_id, province_id)
);


-- =====================================================================
-- 2. USER MANAGEMENT
-- =====================================================================

CREATE TABLE users (
    user_id        BIGSERIAL PRIMARY KEY,
    full_name      VARCHAR(150) NOT NULL,
    email          VARCHAR(150) NOT NULL UNIQUE,
    password_hash  TEXT NOT NULL,
    phone          VARCHAR(20),
    role           VARCHAR(30) NOT NULL DEFAULT 'STUDENT',
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_users_role
        CHECK (role IN ('STUDENT', 'ADMIN', 'DATA_MANAGER', 'REVIEWER'))
);

CREATE TABLE student_profiles (
    profile_id           BIGSERIAL PRIMARY KEY,
    user_id              BIGINT NOT NULL UNIQUE
        REFERENCES users(user_id) ON DELETE CASCADE,
    date_of_birth        DATE,
    gender               VARCHAR(20),
    domicile_province_id INT
        REFERENCES provinces(province_id) ON DELETE SET NULL,
    domicile_district_id INT
        REFERENCES districts(district_id) ON DELETE SET NULL,
    current_level        VARCHAR(30),
    created_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_student_current_level
        CHECK (current_level IS NULL
               OR current_level IN ('UNDERGRADUATE', 'MASTERS'))
);


-- =====================================================================
-- 3. ACADEMIC INFORMATION
-- =====================================================================

CREATE TABLE qualifications (
    qualification_id    BIGSERIAL PRIMARY KEY,
    profile_id          BIGINT NOT NULL
        REFERENCES student_profiles(profile_id) ON DELETE CASCADE,
    qualification_type  VARCHAR(50) NOT NULL,
    academic_group      VARCHAR(100),
    major_field         VARCHAR(100),
    result_status       VARCHAR(20) NOT NULL DEFAULT 'FINAL',
    passing_year        SMALLINT,

    CONSTRAINT chk_qualification_result_status
        CHECK (result_status IN ('FINAL', 'EXPECTED', 'AWAITING'))
);

CREATE TABLE academic_results (
    result_id         BIGSERIAL PRIMARY KEY,
    qualification_id  BIGINT NOT NULL UNIQUE
        REFERENCES qualifications(qualification_id) ON DELETE CASCADE,
    obtained_marks    NUMERIC(10,2),
    total_marks       NUMERIC(10,2),
    percentage        NUMERIC(5,2)
        GENERATED ALWAYS AS (
            CASE
                WHEN total_marks IS NOT NULL AND total_marks > 0
                THEN ROUND((obtained_marks / total_marks) * 100, 2)
                ELSE NULL
            END
        ) STORED,
    cgpa              NUMERIC(4,2),
    cgpa_scale        NUMERIC(4,2),
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_academic_marks_nonnegative
        CHECK (
            (obtained_marks IS NULL OR obtained_marks >= 0)
            AND (total_marks IS NULL OR total_marks > 0)
        ),

    CONSTRAINT chk_academic_marks_limit
        CHECK (
            obtained_marks IS NULL
            OR total_marks IS NULL
            OR obtained_marks <= total_marks
        ),

    CONSTRAINT chk_academic_cgpa
        CHECK (cgpa IS NULL OR cgpa >= 0),

    CONSTRAINT chk_academic_cgpa_scale
        CHECK (cgpa_scale IS NULL OR cgpa_scale > 0)
);


-- =====================================================================
-- 4. UNIVERSITY AND PROGRAM MANAGEMENT
-- =====================================================================

CREATE TABLE universities (
    university_id       BIGSERIAL PRIMARY KEY,
    university_name     VARCHAR(200) NOT NULL UNIQUE,
    abbreviation        VARCHAR(30),
    sector              VARCHAR(20),
    province_id         INT
        REFERENCES provinces(province_id) ON DELETE SET NULL,
    district_id         INT
        REFERENCES districts(district_id) ON DELETE SET NULL,
    website_url         VARCHAR(500),
    latitude            NUMERIC(9,6),
    longitude           NUMERIC(9,6),
    recognition_status  VARCHAR(50),
    data_status         VARCHAR(30) NOT NULL DEFAULT 'UNVERIFIED',
    description         TEXT,
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_university_sector
        CHECK (sector IS NULL OR sector IN ('PUBLIC', 'PRIVATE')),

    CONSTRAINT chk_university_data_status
        CHECK (data_status IN ('UNVERIFIED', 'PARTIAL', 'VERIFIED')),

    CONSTRAINT chk_university_coordinates
        CHECK (
            (latitude IS NULL AND longitude IS NULL)
            OR
            (latitude BETWEEN -90 AND 90
             AND longitude BETWEEN -180 AND 180)
        )
);

CREATE TABLE campuses (
    campus_id        BIGSERIAL PRIMARY KEY,
    university_id    BIGINT NOT NULL
        REFERENCES universities(university_id) ON DELETE CASCADE,
    campus_name      VARCHAR(150) NOT NULL,
    province_id      INT
        REFERENCES provinces(province_id) ON DELETE SET NULL,
    district_id      INT
        REFERENCES districts(district_id) ON DELETE SET NULL,
    address          TEXT,
    latitude         NUMERIC(9,6),
    longitude        NUMERIC(9,6),
    is_main_campus   BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT uq_campus_university_name
        UNIQUE (university_id, campus_name),

    CONSTRAINT uq_campus_university_pair
        UNIQUE (campus_id, university_id),

    CONSTRAINT chk_campus_coordinates
        CHECK (
            (latitude IS NULL AND longitude IS NULL)
            OR
            (latitude BETWEEN -90 AND 90
             AND longitude BETWEEN -180 AND 180)
        )
);

CREATE TABLE programs (
    program_id      BIGSERIAL PRIMARY KEY,
    program_name    VARCHAR(150) NOT NULL,
    academic_level  VARCHAR(30) NOT NULL,
    degree_type     VARCHAR(50),
    field_of_study  VARCHAR(100),
    duration_years  NUMERIC(3,1),
    description     TEXT,

    CONSTRAINT chk_program_academic_level
        CHECK (academic_level IN ('UNDERGRADUATE', 'MASTERS')),

    CONSTRAINT chk_program_duration
        CHECK (duration_years IS NULL OR duration_years > 0),

    -- FIX 2: empty degree_type / field_of_study no longer allow duplicates
    CONSTRAINT uq_program_definition
        UNIQUE NULLS NOT DISTINCT
        (program_name, academic_level, degree_type, field_of_study)
);

CREATE TABLE program_offerings (
    offering_id     BIGSERIAL PRIMARY KEY,
    university_id   BIGINT NOT NULL
        REFERENCES universities(university_id) ON DELETE CASCADE,
    campus_id       BIGINT,
    program_id      BIGINT NOT NULL
        REFERENCES programs(program_id) ON DELETE RESTRICT,
    department      VARCHAR(150),
    semester_type   VARCHAR(30),
    study_mode      VARCHAR(30),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT fk_offering_campus_university
        FOREIGN KEY (campus_id, university_id)
        REFERENCES campuses(campus_id, university_id)
        ON DELETE CASCADE,

    -- FIX 2: empty campus / semester / study mode no longer allow duplicates
    CONSTRAINT uq_program_offering
        UNIQUE NULLS NOT DISTINCT
        (university_id, campus_id, program_id, semester_type, study_mode),

    CONSTRAINT uq_offering_university_pair
        UNIQUE (offering_id, university_id)
);


-- =====================================================================
-- 5. ADMISSION INFORMATION
-- =====================================================================

CREATE TABLE admission_cycles (
    cycle_id                BIGSERIAL PRIMARY KEY,
    offering_id             BIGINT NOT NULL
        REFERENCES program_offerings(offering_id) ON DELETE CASCADE,
    cycle_name              VARCHAR(50) NOT NULL,
    admission_year          SMALLINT NOT NULL,
    application_start_date  DATE,
    application_end_date    DATE,
    cycle_status            VARCHAR(20) NOT NULL DEFAULT 'UPCOMING',
    created_at              TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_admission_cycle_status
        CHECK (cycle_status IN ('UPCOMING', 'OPEN', 'CLOSED', 'CANCELLED')),

    CONSTRAINT chk_admission_cycle_dates
        CHECK (
            application_start_date IS NULL
            OR application_end_date IS NULL
            OR application_end_date >= application_start_date
        ),

    CONSTRAINT uq_offering_cycle
        UNIQUE (offering_id, cycle_name, admission_year),

    CONSTRAINT uq_cycle_offering_pair
        UNIQUE (cycle_id, offering_id)
);

CREATE TABLE eligibility_rules (
    rule_id                  BIGSERIAL PRIMARY KEY,
    offering_id              BIGINT NOT NULL,
    cycle_id                 BIGINT,
    qualification_group      VARCHAR(100),
    minimum_percentage       NUMERIC(5,2),
    required_subjects        TEXT,
    additional_requirements  TEXT,

    CONSTRAINT fk_eligibility_offering
        FOREIGN KEY (offering_id)
        REFERENCES program_offerings(offering_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_eligibility_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_eligibility_minimum_percentage
        CHECK (
            minimum_percentage IS NULL
            OR minimum_percentage BETWEEN 0 AND 100
        )
);

CREATE TABLE tests (
    test_id          BIGSERIAL PRIMARY KEY,
    test_name        VARCHAR(100) NOT NULL UNIQUE,
    test_category    VARCHAR(50),
    conducting_body  VARCHAR(150),
    description      TEXT,
    validity_period  INT,
    official_url     VARCHAR(500),

    CONSTRAINT chk_test_validity
        CHECK (validity_period IS NULL OR validity_period >= 0)
);

CREATE TABLE student_test_attempts (
    attempt_id      BIGSERIAL PRIMARY KEY,
    profile_id      BIGINT NOT NULL
        REFERENCES student_profiles(profile_id) ON DELETE CASCADE,
    test_id         BIGINT NOT NULL
        REFERENCES tests(test_id) ON DELETE RESTRICT,
    obtained_score  NUMERIC(8,2),
    total_score     NUMERIC(8,2),
    test_date       DATE,
    result_status   VARCHAR(20) NOT NULL DEFAULT 'FINAL',

    CONSTRAINT chk_test_attempt_status
        CHECK (result_status IN ('FINAL', 'EXPECTED', 'AWAITING')),

    CONSTRAINT chk_test_attempt_scores
        CHECK (
            (obtained_score IS NULL OR obtained_score >= 0)
            AND (total_score IS NULL OR total_score > 0)
            AND (
                obtained_score IS NULL
                OR total_score IS NULL
                OR obtained_score <= total_score
            )
        )
);

CREATE TABLE program_test_requirements (
    requirement_id  BIGSERIAL PRIMARY KEY,
    offering_id     BIGINT NOT NULL,
    cycle_id        BIGINT,
    test_id         BIGINT NOT NULL
        REFERENCES tests(test_id) ON DELETE RESTRICT,
    is_required     BOOLEAN NOT NULL DEFAULT FALSE,
    minimum_score   NUMERIC(8,2),
    validity_months INT,

    CONSTRAINT fk_test_requirement_offering
        FOREIGN KEY (offering_id)
        REFERENCES program_offerings(offering_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_test_requirement_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_test_requirement_score
        CHECK (minimum_score IS NULL OR minimum_score >= 0),

    CONSTRAINT chk_test_requirement_validity
        CHECK (validity_months IS NULL OR validity_months >= 0)
);

CREATE TABLE merit_history (
    merit_history_id  BIGSERIAL PRIMARY KEY,
    offering_id       BIGINT NOT NULL
        REFERENCES program_offerings(offering_id) ON DELETE CASCADE,
    admission_year    SMALLINT NOT NULL,
    quota_category    VARCHAR(100),
    seat_type         VARCHAR(100),
    closing_merit     NUMERIC(5,2) NOT NULL,
    source_url        VARCHAR(500),
    recorded_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_merit_closing_value
        CHECK (closing_merit BETWEEN 0 AND 100),

    CONSTRAINT uq_merit_history
        UNIQUE NULLS NOT DISTINCT
        (offering_id, admission_year, quota_category, seat_type)
);

CREATE TABLE program_fees (
    fee_id          BIGSERIAL PRIMARY KEY,
    cycle_id        BIGINT NOT NULL
        REFERENCES admission_cycles(cycle_id) ON DELETE CASCADE,
    semester_fee    NUMERIC(12,2),
    admission_fee   NUMERIC(12,2),
    other_charges   NUMERIC(12,2) NOT NULL DEFAULT 0,
    currency        VARCHAR(10) NOT NULL DEFAULT 'PKR',

    CONSTRAINT chk_program_fee_values
        CHECK (
            (semester_fee IS NULL OR semester_fee >= 0)
            AND (admission_fee IS NULL OR admission_fee >= 0)
            AND other_charges >= 0
        ),

    CONSTRAINT uq_program_fee_cycle
        UNIQUE (cycle_id)
);

CREATE TABLE scholarships (
    scholarship_id        BIGSERIAL PRIMARY KEY,
    university_id         BIGINT NOT NULL
        REFERENCES universities(university_id) ON DELETE CASCADE,
    offering_id           BIGINT,
    cycle_id              BIGINT,
    scholarship_name      VARCHAR(150) NOT NULL,
    eligibility_criteria  TEXT,
    scholarship_amount    NUMERIC(12,2),
    percentage_coverage   NUMERIC(5,2),
    application_deadline  DATE,
    is_active             BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT fk_scholarship_offering_university
        FOREIGN KEY (offering_id, university_id)
        REFERENCES program_offerings(offering_id, university_id)
        ON DELETE CASCADE,

    -- FIX 3: the cycle must belong to the same offering
    CONSTRAINT fk_scholarship_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE SET NULL (cycle_id),

    CONSTRAINT chk_scholarship_cycle_needs_offering
        CHECK (cycle_id IS NULL OR offering_id IS NOT NULL),

    CONSTRAINT chk_scholarship_amount
        CHECK (scholarship_amount IS NULL OR scholarship_amount >= 0),

    CONSTRAINT chk_scholarship_coverage
        CHECK (
            percentage_coverage IS NULL
            OR percentage_coverage BETWEEN 0 AND 100
        )
);

CREATE TABLE admission_events (
    event_id      BIGSERIAL PRIMARY KEY,
    cycle_id      BIGINT NOT NULL
        REFERENCES admission_cycles(cycle_id) ON DELETE CASCADE,
    event_title   VARCHAR(150) NOT NULL,
    event_type    VARCHAR(50),
    event_date    DATE,
    description   TEXT,
    official_url  VARCHAR(500)
);


-- =====================================================================
-- 6. STUDENT PREFERENCES AND SHORTLISTING
-- =====================================================================

CREATE TABLE student_preferences (
    preference_id          BIGSERIAL PRIMARY KEY,
    profile_id             BIGINT NOT NULL UNIQUE
        REFERENCES student_profiles(profile_id) ON DELETE CASCADE,
    preferred_field        VARCHAR(100),
    preferred_province_id  INT
        REFERENCES provinces(province_id) ON DELETE SET NULL,
    preferred_city         VARCHAR(100),
    preferred_sector       VARCHAR(20),
    maximum_fee            NUMERIC(12,2),
    hostel_required        BOOLEAN NOT NULL DEFAULT FALSE,
    scholarship_required   BOOLEAN NOT NULL DEFAULT FALSE,
    study_mode             VARCHAR(30),
    maximum_distance       NUMERIC(8,2),
    updated_at             TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_preference_sector
        CHECK (preferred_sector IS NULL
               OR preferred_sector IN ('PUBLIC', 'PRIVATE')),

    CONSTRAINT chk_preference_fee
        CHECK (maximum_fee IS NULL OR maximum_fee >= 0),

    CONSTRAINT chk_preference_distance
        CHECK (maximum_distance IS NULL OR maximum_distance >= 0)
);

CREATE TABLE shortlists (
    shortlist_id  BIGSERIAL PRIMARY KEY,
    profile_id    BIGINT NOT NULL
        REFERENCES student_profiles(profile_id) ON DELETE CASCADE,
    offering_id   BIGINT NOT NULL
        REFERENCES program_offerings(offering_id) ON DELETE CASCADE,
    cycle_id      BIGINT,
    added_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notes         TEXT,

    -- FIX 3: the cycle must belong to the same offering
    CONSTRAINT fk_shortlist_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE SET NULL (cycle_id),

    -- FIX 2: a program cannot be shortlisted twice with an empty cycle
    CONSTRAINT uq_student_shortlist
        UNIQUE NULLS NOT DISTINCT (profile_id, offering_id, cycle_id)
);


-- =====================================================================
-- 7. ADMISSION CALCULATIONS AND COMPARISONS
-- =====================================================================

CREATE TABLE admission_calculations (
    calculation_id      BIGSERIAL PRIMARY KEY,
    profile_id          BIGINT NOT NULL
        REFERENCES student_profiles(profile_id) ON DELETE CASCADE,
    calculation_type    VARCHAR(50),
    calculation_status  VARCHAR(30) NOT NULL DEFAULT 'COMPLETED',
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_calculation_status
        CHECK (calculation_status IN ('PENDING', 'COMPLETED', 'FAILED'))
);

CREATE TABLE calculation_inputs (
    input_id          BIGSERIAL PRIMARY KEY,
    calculation_id    BIGINT NOT NULL
        REFERENCES admission_calculations(calculation_id) ON DELETE CASCADE,
    qualification_id  BIGINT
        REFERENCES qualifications(qualification_id) ON DELETE SET NULL,
    component_name    VARCHAR(100) NOT NULL,
    obtained_marks    NUMERIC(10,2),
    total_marks       NUMERIC(10,2),
    result_status     VARCHAR(20) NOT NULL DEFAULT 'FINAL',

    CONSTRAINT chk_calculation_input_status
        CHECK (result_status IN ('FINAL', 'EXPECTED', 'UNKNOWN')),

    CONSTRAINT chk_calculation_input_values
        CHECK (
            (obtained_marks IS NULL OR obtained_marks >= 0)
            AND (total_marks IS NULL OR total_marks > 0)
            AND (
                obtained_marks IS NULL
                OR total_marks IS NULL
                OR obtained_marks <= total_marks
            )
        )
);

CREATE TABLE calculation_results (
    result_id                 BIGSERIAL PRIMARY KEY,
    calculation_id            BIGINT NOT NULL
        REFERENCES admission_calculations(calculation_id) ON DELETE CASCADE,
    offering_id               BIGINT NOT NULL
        REFERENCES program_offerings(offering_id) ON DELETE CASCADE,
    cycle_id                  BIGINT,
    eligibility_status        VARCHAR(30),
    required_marks            NUMERIC(10,2),
    historical_competitiveness VARCHAR(50),
    recommendation_rank       SMALLINT,
    match_score               NUMERIC(5,2),
    result_summary            TEXT,
    calculated_at             TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- FIX 3: the cycle must belong to the same offering
    CONSTRAINT fk_calculation_result_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE SET NULL (cycle_id),

    CONSTRAINT chk_calculation_match_score
        CHECK (match_score IS NULL OR match_score BETWEEN 0 AND 100),

    CONSTRAINT chk_calculation_recommendation_rank
        CHECK (recommendation_rank IS NULL OR recommendation_rank > 0),

    CONSTRAINT uq_calculation_offering_cycle
        UNIQUE NULLS NOT DISTINCT (calculation_id, offering_id, cycle_id)
);

CREATE TABLE comparisons (
    comparison_id    BIGSERIAL PRIMARY KEY,
    profile_id       BIGINT NOT NULL
        REFERENCES student_profiles(profile_id) ON DELETE CASCADE,
    comparison_name  VARCHAR(150),
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE comparison_items (
    comparison_item_id  BIGSERIAL PRIMARY KEY,
    comparison_id       BIGINT NOT NULL
        REFERENCES comparisons(comparison_id) ON DELETE CASCADE,
    offering_id         BIGINT NOT NULL
        REFERENCES program_offerings(offering_id) ON DELETE CASCADE,
    cycle_id            BIGINT,
    position            SMALLINT,

    -- FIX 3: the cycle must belong to the same offering
    CONSTRAINT fk_comparison_item_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE SET NULL (cycle_id),

    -- FIX 2: the same program cannot be added twice with an empty cycle
    CONSTRAINT uq_comparison_offering
        UNIQUE NULLS NOT DISTINCT (comparison_id, offering_id, cycle_id),

    CONSTRAINT uq_comparison_position
        UNIQUE (comparison_id, position),

    CONSTRAINT chk_comparison_position
        CHECK (position IS NULL OR position BETWEEN 1 AND 10)
);


-- =====================================================================
-- 8. WEB SCRAPING AND DATA MANAGEMENT
-- =====================================================================

CREATE TABLE scraping_sources (
    scraping_source_id  BIGSERIAL PRIMARY KEY,
    university_id       BIGINT NOT NULL
        REFERENCES universities(university_id) ON DELETE CASCADE,
    source_title        VARCHAR(200) NOT NULL,
    source_url          VARCHAR(1000) NOT NULL UNIQUE,
    source_type         VARCHAR(50),
    scraping_frequency  VARCHAR(30),
    last_scraped_at     TIMESTAMP,
    next_scraping_at    TIMESTAMP,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE scraping_jobs (
    job_id                BIGSERIAL PRIMARY KEY,
    scraping_source_id    BIGINT NOT NULL
        REFERENCES scraping_sources(scraping_source_id) ON DELETE CASCADE,
    triggered_by_user_id  BIGINT
        REFERENCES users(user_id) ON DELETE SET NULL,
    trigger_type          VARCHAR(20) NOT NULL,
    started_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at          TIMESTAMP,
    job_status            VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    records_collected     INT NOT NULL DEFAULT 0,

    CONSTRAINT chk_scraping_trigger_type
        CHECK (trigger_type IN ('SCHEDULED', 'MANUAL')),

    CONSTRAINT chk_scraping_job_status
        CHECK (job_status IN ('PENDING', 'RUNNING', 'SUCCESS', 'FAILED')),

    CONSTRAINT chk_scraping_records_collected
        CHECK (records_collected >= 0),

    CONSTRAINT chk_scraping_job_times
        CHECK (completed_at IS NULL OR completed_at >= started_at)
);

CREATE TABLE scraping_logs (
    log_id         BIGSERIAL PRIMARY KEY,
    job_id         BIGINT NOT NULL
        REFERENCES scraping_jobs(job_id) ON DELETE CASCADE,
    log_level      VARCHAR(20) NOT NULL,
    log_message    TEXT NOT NULL,
    error_details  TEXT,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_scraping_log_level
        CHECK (log_level IN ('INFO', 'WARNING', 'ERROR'))
);

CREATE TABLE scraped_records (
    record_id          BIGSERIAL PRIMARY KEY,
    job_id             BIGINT NOT NULL
        REFERENCES scraping_jobs(job_id) ON DELETE CASCADE,
    record_type        VARCHAR(50) NOT NULL,
    extracted_data     JSONB NOT NULL,
    validation_status  VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    collected_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_scraped_record_validation
        CHECK (validation_status IN
               ('PENDING', 'VALID', 'REJECTED', 'NEEDS_REVIEW'))
);

CREATE TABLE data_reviews (
    review_id      BIGSERIAL PRIMARY KEY,
    record_id      BIGINT NOT NULL
        REFERENCES scraped_records(record_id) ON DELETE CASCADE,
    reviewer_id    BIGINT NOT NULL
        REFERENCES users(user_id) ON DELETE RESTRICT,
    review_status  VARCHAR(20) NOT NULL,
    review_notes   TEXT,
    reviewed_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_data_review_status
        CHECK (review_status IN ('PENDING', 'APPROVED', 'REJECTED'))
);

CREATE TABLE data_change_history (
    change_id           BIGSERIAL PRIMARY KEY,
    record_type         VARCHAR(100) NOT NULL,
    record_id           BIGINT NOT NULL,
    field_name          VARCHAR(100) NOT NULL,
    old_value           TEXT,
    new_value           TEXT,
    changed_by_user_id  BIGINT
        REFERENCES users(user_id) ON DELETE SET NULL,
    change_source       VARCHAR(30) NOT NULL,
    changed_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_data_change_source
        CHECK (change_source IN ('SCRAPER', 'ADMIN', 'SYSTEM'))
);

CREATE TABLE admin_notifications (
    notification_id       BIGSERIAL PRIMARY KEY,
    admin_id              BIGINT NOT NULL
        REFERENCES users(user_id) ON DELETE CASCADE,
    notification_type     VARCHAR(50) NOT NULL,
    notification_message  TEXT NOT NULL,
    is_read               BOOLEAN NOT NULL DEFAULT FALSE,
    created_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE audit_logs (
    log_id       BIGSERIAL PRIMARY KEY,
    admin_id     BIGINT
        REFERENCES users(user_id) ON DELETE SET NULL,
    action       VARCHAR(100) NOT NULL,
    entity_type  VARCHAR(100),
    entity_id    BIGINT,
    details      JSONB,
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- =====================================================================
-- 9. USER REQUESTS
-- =====================================================================

CREATE TABLE university_requests (
    request_id         BIGSERIAL PRIMARY KEY,
    profile_id         BIGINT
        REFERENCES student_profiles(profile_id) ON DELETE SET NULL,
    university_name    VARCHAR(200) NOT NULL,
    requested_program  VARCHAR(150),
    request_status     VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    requested_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_university_request_status
        CHECK (request_status IN
               ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'REJECTED'))
);


-- =====================================================================
-- 10. (reserved)
-- =====================================================================


-- =====================================================================
-- 11. GENERIC MERIT FORMULAS (NEW)
--
-- How it works
--   * Every program offering can have one formula per admission cycle
--     (and optionally per seat type).
--   * A formula is a list of components (merit_components), each with
--     a weight, an optional minimum and a rule for turning the raw
--     value into a percentage.
--   * Aggregate = sum(weight * normalised component %) / 100
--                 + bonus marks (merit_bonus_rules, up to the cap).
--   * Weights are NOT stored in fixed columns, so any university's
--     formula fits: 10/40/50, test only, Part 1 and Part 2 separate,
--     CGPA based, interview based, and so on.
--   * model_type follows the five shapes in the design document:
--       WEIGHTED               A  weighted components
--       TEST_ONLY              B  ranked by test score
--       WEIGHTED_WITH_MINIMUMS C  weighted, each part has a minimum
--       MULTI_STAGE            D  test, then merit, then interview
--       TEXT_ONLY              E  text only, no calculation
--   * Scraped data enters as DRAFT or NEEDS_REVIEW. A formula can be
--     marked VERIFIED only if it has a source link, a verifier, and
--     component weights that add up to 100 (TEXT_ONLY is exempt).
-- =====================================================================

CREATE TABLE merit_formulas (
    formula_id                  BIGSERIAL PRIMARY KEY,
    offering_id                 BIGINT NOT NULL,
    cycle_id                    BIGINT NOT NULL,
    seat_type                   VARCHAR(100),
    formula_name                VARCHAR(150),
    model_type                  VARCHAR(30) NOT NULL DEFAULT 'WEIGHTED',
    minimum_overall_percentage  NUMERIC(5,2),
    formula_text                TEXT,
    source_url                  VARCHAR(500),
    scraped_record_id           BIGINT
        REFERENCES scraped_records(record_id) ON DELETE SET NULL,
    data_status                 VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
    verified_by_user_id         BIGINT
        REFERENCES users(user_id) ON DELETE RESTRICT,
    verified_at                 TIMESTAMP,
    created_at                  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at                  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_formula_cycle_offering
        FOREIGN KEY (cycle_id, offering_id)
        REFERENCES admission_cycles(cycle_id, offering_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_formula_model_type
        CHECK (model_type IN
               ('WEIGHTED', 'TEST_ONLY', 'WEIGHTED_WITH_MINIMUMS',
                'MULTI_STAGE', 'TEXT_ONLY')),

    CONSTRAINT chk_formula_data_status
        CHECK (data_status IN ('DRAFT', 'NEEDS_REVIEW', 'VERIFIED')),

    CONSTRAINT chk_formula_minimum_overall
        CHECK (
            minimum_overall_percentage IS NULL
            OR minimum_overall_percentage BETWEEN 0 AND 100
        ),

    CONSTRAINT chk_formula_text_only_has_text
        CHECK (model_type <> 'TEXT_ONLY' OR formula_text IS NOT NULL),

    CONSTRAINT chk_formula_verified_has_proof
        CHECK (
            data_status <> 'VERIFIED'
            OR (
                source_url IS NOT NULL
                AND verified_by_user_id IS NOT NULL
                AND verified_at IS NOT NULL
            )
        ),

    CONSTRAINT uq_merit_formula
        UNIQUE NULLS NOT DISTINCT (offering_id, cycle_id, seat_type)
);

CREATE TABLE merit_components (
    component_id         BIGSERIAL PRIMARY KEY,
    formula_id           BIGINT NOT NULL
        REFERENCES merit_formulas(formula_id) ON DELETE CASCADE,
    source_type          VARCHAR(30) NOT NULL,
    test_id              BIGINT
        REFERENCES tests(test_id) ON DELETE RESTRICT,
    component_label      VARCHAR(100),
    weight               NUMERIC(5,2) NOT NULL,
    maximum_marks        NUMERIC(10,2),
    minimum_percentage   NUMERIC(5,2),
    normalisation_method VARCHAR(30) NOT NULL DEFAULT 'MARKS_OVER_TOTAL',
    normalisation_note   TEXT,
    display_order        SMALLINT NOT NULL DEFAULT 1,

    CONSTRAINT chk_component_source_type
        CHECK (source_type IN
               ('MATRIC', 'INTERMEDIATE', 'INTERMEDIATE_PART1',
                'INTERMEDIATE_PART2', 'BACHELOR', 'TEST',
                'INTERVIEW', 'OTHER')),

    CONSTRAINT chk_component_test_only_for_tests
        CHECK (test_id IS NULL OR source_type = 'TEST'),

    CONSTRAINT chk_component_weight
        CHECK (weight BETWEEN 0 AND 100),

    CONSTRAINT chk_component_maximum_marks
        CHECK (maximum_marks IS NULL OR maximum_marks > 0),

    CONSTRAINT chk_component_minimum_percentage
        CHECK (
            minimum_percentage IS NULL
            OR minimum_percentage BETWEEN 0 AND 100
        ),

    CONSTRAINT chk_component_normalisation
        CHECK (normalisation_method IN
               ('MARKS_OVER_TOTAL', 'CGPA_OVER_SCALE', 'LOOKUP_TABLE')),

    CONSTRAINT uq_merit_component
        UNIQUE NULLS NOT DISTINCT
        (formula_id, source_type, test_id, component_label)
);

CREATE TABLE merit_bonus_rules (
    bonus_id         BIGSERIAL PRIMARY KEY,
    formula_id       BIGINT NOT NULL
        REFERENCES merit_formulas(formula_id) ON DELETE CASCADE,
    bonus_type       VARCHAR(50) NOT NULL,
    description      TEXT,
    bonus_marks      NUMERIC(6,2) NOT NULL,
    bonus_unit       VARCHAR(10) NOT NULL DEFAULT 'POINTS',
    maximum_bonus    NUMERIC(6,2),
    condition_text   TEXT,

    CONSTRAINT chk_bonus_marks
        CHECK (bonus_marks >= 0),

    CONSTRAINT chk_bonus_unit
        CHECK (bonus_unit IN ('POINTS', 'PERCENT')),

    CONSTRAINT chk_bonus_maximum
        CHECK (maximum_bonus IS NULL OR maximum_bonus >= 0),

    CONSTRAINT uq_merit_bonus
        UNIQUE (formula_id, bonus_type)
);

CREATE TABLE merit_stages (
    stage_id        BIGSERIAL PRIMARY KEY,
    formula_id      BIGINT NOT NULL
        REFERENCES merit_formulas(formula_id) ON DELETE CASCADE,
    stage_order     SMALLINT NOT NULL,
    stage_type      VARCHAR(30) NOT NULL,
    stage_name      VARCHAR(100),
    description     TEXT,
    is_calculable   BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT chk_stage_order
        CHECK (stage_order > 0),

    CONSTRAINT chk_stage_type
        CHECK (stage_type IN
               ('TEST', 'MERIT_LIST', 'INTERVIEW', 'FINAL_LIST', 'OTHER')),

    CONSTRAINT uq_merit_stage_order
        UNIQUE (formula_id, stage_order)
);


-- ---------------------------------------------------------------------
-- Weight check: a VERIFIED formula (except TEXT_ONLY) must have
-- component weights that add up to 100.
--   * Checked when a formula is inserted or its status/model changes.
--   * Checked at COMMIT when components change (deferred), so several
--     components can be inserted in one transaction.
-- Typical flow: insert the formula as DRAFT, insert its components,
-- then update the formula to VERIFIED.
-- ---------------------------------------------------------------------

CREATE OR REPLACE FUNCTION fn_check_formula_weights(p_formula_id BIGINT)
RETURNS VOID AS $$
DECLARE
    v_status  VARCHAR(20);
    v_model   VARCHAR(30);
    v_total   NUMERIC;
BEGIN
    SELECT data_status, model_type
      INTO v_status, v_model
      FROM merit_formulas
     WHERE formula_id = p_formula_id;

    IF NOT FOUND THEN
        RETURN;
    END IF;

    IF v_status = 'VERIFIED' AND v_model <> 'TEXT_ONLY' THEN
        SELECT COALESCE(SUM(weight), 0)
          INTO v_total
          FROM merit_components
         WHERE formula_id = p_formula_id;

        IF ABS(v_total - 100) > 0.01 THEN
            RAISE EXCEPTION
                'Formula % cannot be VERIFIED: component weights add up to % (must be 100)',
                p_formula_id, v_total;
        END IF;
    END IF;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION trg_formula_weights_from_formula()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM fn_check_formula_weights(NEW.formula_id);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION trg_formula_weights_from_component()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        PERFORM fn_check_formula_weights(NEW.formula_id);
    END IF;
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        PERFORM fn_check_formula_weights(OLD.formula_id);
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_merit_formula_weights
AFTER INSERT OR UPDATE OF data_status, model_type ON merit_formulas
FOR EACH ROW
EXECUTE FUNCTION trg_formula_weights_from_formula();

CREATE CONSTRAINT TRIGGER trg_merit_component_weights
AFTER INSERT OR UPDATE OR DELETE ON merit_components
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION trg_formula_weights_from_component();


-- =====================================================================
-- 12. INDEXES
-- =====================================================================

-- User and academic profile indexes
CREATE INDEX idx_student_profiles_domicile
    ON student_profiles(domicile_province_id, domicile_district_id);

CREATE INDEX idx_qualifications_profile
    ON qualifications(profile_id);

CREATE INDEX idx_qualifications_type
    ON qualifications(qualification_type);

-- Geographical indexes
CREATE INDEX idx_districts_province
    ON districts(province_id);

-- University and campus search indexes
CREATE INDEX idx_universities_province
    ON universities(province_id);

CREATE INDEX idx_universities_district
    ON universities(district_id);

CREATE INDEX idx_universities_sector
    ON universities(sector);

CREATE INDEX idx_campuses_university
    ON campuses(university_id);

CREATE INDEX idx_campuses_city_location
    ON campuses(province_id, district_id);

-- Program and offering indexes
CREATE INDEX idx_programs_field
    ON programs(field_of_study);

CREATE INDEX idx_programs_academic_level
    ON programs(academic_level);

CREATE INDEX idx_offerings_university
    ON program_offerings(university_id);

CREATE INDEX idx_offerings_campus
    ON program_offerings(campus_id);

CREATE INDEX idx_offerings_program
    ON program_offerings(program_id);

CREATE INDEX idx_offerings_active
    ON program_offerings(is_active);

-- Admission indexes
CREATE INDEX idx_admission_cycles_offering_year
    ON admission_cycles(offering_id, admission_year DESC);

CREATE INDEX idx_admission_cycles_status
    ON admission_cycles(cycle_status);

CREATE INDEX idx_eligibility_offering
    ON eligibility_rules(offering_id);

CREATE INDEX idx_test_attempts_profile
    ON student_test_attempts(profile_id);

CREATE INDEX idx_test_requirements_offering
    ON program_test_requirements(offering_id);

CREATE INDEX idx_merit_history_offering_year
    ON merit_history(offering_id, admission_year DESC);

CREATE INDEX idx_scholarships_university
    ON scholarships(university_id);

CREATE INDEX idx_scholarships_offering
    ON scholarships(offering_id);

CREATE INDEX idx_admission_events_cycle_date
    ON admission_events(cycle_id, event_date);

-- Generic merit formula indexes
CREATE INDEX idx_merit_formulas_status
    ON merit_formulas(data_status);

CREATE INDEX idx_merit_formulas_record
    ON merit_formulas(scraped_record_id);

CREATE INDEX idx_merit_components_test
    ON merit_components(test_id);

-- Student preference and shortlist indexes
CREATE INDEX idx_shortlists_profile
    ON shortlists(profile_id);

CREATE INDEX idx_shortlists_offering
    ON shortlists(offering_id);

-- Calculation and comparison indexes
CREATE INDEX idx_calculations_profile_date
    ON admission_calculations(profile_id, created_at DESC);

CREATE INDEX idx_calculation_inputs_calculation
    ON calculation_inputs(calculation_id);

CREATE INDEX idx_calculation_results_calculation
    ON calculation_results(calculation_id);

CREATE INDEX idx_calculation_results_offering
    ON calculation_results(offering_id);

CREATE INDEX idx_comparisons_profile_date
    ON comparisons(profile_id, created_at DESC);

CREATE INDEX idx_comparison_items_offering
    ON comparison_items(offering_id);

-- Scraping and data quality indexes
CREATE INDEX idx_scraping_sources_university
    ON scraping_sources(university_id);

CREATE INDEX idx_scraping_sources_next_run
    ON scraping_sources(next_scraping_at)
    WHERE is_active = TRUE;

CREATE INDEX idx_scraping_jobs_source_date
    ON scraping_jobs(scraping_source_id, started_at DESC);

CREATE INDEX idx_scraping_jobs_status
    ON scraping_jobs(job_status);

CREATE INDEX idx_scraping_logs_job
    ON scraping_logs(job_id);

CREATE INDEX idx_scraped_records_job
    ON scraped_records(job_id);

CREATE INDEX idx_scraped_records_validation
    ON scraped_records(validation_status);

CREATE INDEX idx_scraped_records_data
    ON scraped_records USING GIN(extracted_data);

CREATE INDEX idx_data_reviews_record
    ON data_reviews(record_id);

CREATE INDEX idx_data_reviews_reviewer
    ON data_reviews(reviewer_id);

CREATE INDEX idx_data_change_history_record
    ON data_change_history(record_type, record_id);

CREATE INDEX idx_admin_notifications_admin_unread
    ON admin_notifications(admin_id, is_read, created_at DESC);

CREATE INDEX idx_audit_logs_admin_date
    ON audit_logs(admin_id, created_at DESC);

CREATE INDEX idx_audit_logs_entity
    ON audit_logs(entity_type, entity_id);

-- User request indexes
CREATE INDEX idx_university_requests_status_date
    ON university_requests(request_status, requested_at DESC);

CREATE INDEX idx_university_requests_profile
    ON university_requests(profile_id);


-- =====================================================================
-- END OF MERITSPHERE DATABASE SCHEMA (v2)
--
-- REMINDERS
--   * The role of a user (ADMIN, REVIEWER) must be checked by the
--     application before admin-only actions; a foreign key alone does
--     not enforce it.
--   * data_change_history.record_id is intentionally not a foreign key
--     because it can point to different tables.
--   * If guest calculations must be saved later, add a guest session
--     table instead of making profile_id mandatory.
-- =====================================================================
