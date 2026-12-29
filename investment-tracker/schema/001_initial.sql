-- 001_initial.sql: first version of the IT Investment Tracker database.
-- Built from docs/data-model.md, which is the source of truth.
-- Apply with: python tools/migrate.py app.db
-- Once applied, never edit this file. Add a new numbered file instead.
--
-- Dates are TEXT as YYYY-MM-DD. Money is whole cents in the _cents fields.
-- Foreign keys only work when the connection runs PRAGMA foreign_keys = ON.

-- One fictional user, with their group and any approval stage.
CREATE TABLE users (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    name TEXT NOT NULL CHECK (length(trim(name)) > 0) CHECK (length(name) <= 120), -- required, not blank, up to 120 characters
    title TEXT NOT NULL CHECK (length(trim(title)) > 0) CHECK (length(title) <= 120), -- required, not blank, up to 120 characters
    email TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(email)) > 0) CHECK (length(email) <= 120), -- required, not blank login name, no duplicates (ignoring capitals)
    password_hash TEXT NOT NULL CHECK (length(trim(password_hash)) > 0) CHECK (length(password_hash) <= 255), -- required, not blank, Werkzeug hash only, never plain text
    grp TEXT NOT NULL CHECK (grp IN ('owner', 'pmo', 'finance', 'leadership')), -- required, one of the four groups
    approver_stage INTEGER UNIQUE CHECK (approver_stage IS NULL OR (typeof(approver_stage) = 'integer' AND approver_stage BETWEEN 1 AND 5)), -- optional whole number, one approver per stage
    deputy_stage INTEGER UNIQUE CHECK (deputy_stage IS NULL OR (typeof(deputy_stage) = 'integer' AND deputy_stage BETWEEN 1 AND 5)), -- optional whole number, one deputy per stage
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)), -- 1 = active, 0 = inactive
    CHECK (approver_stage IS NULL OR deputy_stage IS NULL OR deputy_stage <> approver_stage) -- nobody deputises for themselves
);

-- One IT investment, from draft through approval, delivery and closure.
CREATE TABLE investments (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    name TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(name)) > 0) CHECK (length(name) <= 120), -- required, not blank, no duplicates (ignoring capitals)
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT, -- must be a real user, who cannot then be deleted
    description TEXT NOT NULL DEFAULT '' CHECK (length(description) <= 2000), -- can be blank, up to 2000 characters
    status TEXT NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft', 'In approval', 'Approved', 'Rejected', 'Returned for rework', 'Cancelled')), -- one of six statuses
    current_stage INTEGER CHECK (current_stage IS NULL OR (typeof(current_stage) = 'integer' AND current_stage BETWEEN 1 AND 5)), -- whole number, empty for a draft and after final approval
    stage_entered TEXT CHECK (stage_entered IS NULL OR stage_entered IS date(stage_entered)), -- empty or a real date
    created_at TEXT NOT NULL CHECK (created_at IS date(created_at)), -- required real date
    updated_at TEXT NOT NULL CHECK (updated_at IS date(updated_at)), -- required real date
    strategic_statement TEXT NOT NULL DEFAULT '' CHECK (length(strategic_statement) <= 2000), -- can be blank, up to 2000 characters
    strategic_tags TEXT NOT NULL DEFAULT '' CHECK (length(strategic_tags) <= 500), -- strategies separated by |, up to 500 characters
    approach TEXT NOT NULL DEFAULT '' CHECK (length(approach) <= 2000), -- can be blank, up to 2000 characters
    scope TEXT NOT NULL DEFAULT '' CHECK (length(scope) <= 2000), -- can be blank, up to 2000 characters
    deliverables TEXT NOT NULL DEFAULT '' CHECK (length(deliverables) <= 2000), -- can be blank, up to 2000 characters
    assumptions TEXT NOT NULL DEFAULT '' CHECK (length(assumptions) <= 2000), -- can be blank, up to 2000 characters
    dependencies TEXT NOT NULL DEFAULT '' CHECK (length(dependencies) <= 2000), -- can be blank, up to 2000 characters
    risks TEXT NOT NULL DEFAULT '' CHECK (length(risks) <= 2000), -- can be blank, up to 2000 characters
    CHECK (status = 'Draft' OR length(trim(strategic_tags)) > 0) -- only a draft can have no strategy tag
);

-- The current state of one approval stage for one investment.
CREATE TABLE approvals (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    stage INTEGER NOT NULL CHECK (typeof(stage) = 'integer' AND stage BETWEEN 1 AND 5), -- required, whole-number stage 1 to 5
    stage_name TEXT NOT NULL CHECK (stage_name IN ('Business Case', 'Portfolio Manager review', 'Finance Sign-off', 'Technical / Architecture Review', 'Investment Board')), -- keep identical to STAGES in logic.py
    approver_id INTEGER REFERENCES users(id) ON DELETE RESTRICT, -- optional, but must be a real user, who cannot then be deleted
    status TEXT NOT NULL DEFAULT 'Not yet reached' CHECK (status IN ('Not yet reached', 'Pending', 'Approved', 'Rejected', 'Returned for rework')), -- one of five statuses
    decision_date TEXT CHECK (decision_date IS NULL OR decision_date IS date(decision_date)), -- empty or a real date
    comments TEXT NOT NULL DEFAULT '' CHECK (length(comments) <= 2000), -- can be blank, up to 2000 characters
    conditions TEXT NOT NULL DEFAULT '' CHECK (length(conditions) <= 2000), -- can be blank, up to 2000 characters
    UNIQUE (investment_id, stage) -- each stage appears once per investment
);

-- One approval decision that has been made. Never changed or removed.
CREATE TABLE approval_history (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE RESTRICT, -- blocks deleting an investment that has decisions
    stage INTEGER NOT NULL CHECK (typeof(stage) = 'integer' AND stage BETWEEN 1 AND 5), -- required, whole-number stage 1 to 5
    stage_name TEXT NOT NULL CHECK (stage_name IN ('Business Case', 'Portfolio Manager review', 'Finance Sign-off', 'Technical / Architecture Review', 'Investment Board')), -- keep identical to STAGES in logic.py
    approver_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT, -- must be a real user, who cannot then be deleted
    approver_name TEXT NOT NULL CHECK (length(trim(approver_name)) > 0) CHECK (length(approver_name) <= 120), -- required, not blank, up to 120 characters
    decision TEXT NOT NULL CHECK (decision IN ('Approved', 'Rejected', 'Returned for rework')), -- one of three decisions
    decision_date TEXT NOT NULL CHECK (decision_date IS date(decision_date)), -- required real date
    comments TEXT NOT NULL DEFAULT '' CHECK (length(comments) <= 2000), -- up to 2000 characters
    conditions TEXT NOT NULL DEFAULT '' CHECK (length(conditions) <= 2000), -- can be blank, up to 2000 characters
    CHECK (decision = 'Approved' OR length(trim(comments)) > 0) -- rejecting or returning needs a comment
);

-- One year's budget, forecast and actual costs for an investment.
CREATE TABLE costs (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    fy INTEGER NOT NULL CHECK (typeof(fy) = 'integer' AND fy BETWEEN 2000 AND 2100), -- required financial year, a whole number
    budget_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(budget_cents) = 'integer' AND budget_cents >= 0), -- whole cents, not negative
    budget REAL GENERATED ALWAYS AS (budget_cents / 100.0) VIRTUAL, -- euro, calculated, for display only
    actual_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(actual_cents) = 'integer' AND actual_cents >= 0), -- whole cents, not negative
    actual REAL GENERATED ALWAYS AS (actual_cents / 100.0) VIRTUAL, -- euro, calculated, for display only
    forecast_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(forecast_cents) = 'integer' AND forecast_cents >= 0), -- whole cents, not negative
    forecast REAL GENERATED ALWAYS AS (forecast_cents / 100.0) VIRTUAL, -- euro, calculated, for display only
    UNIQUE (investment_id, fy) -- one row per investment per year
);

-- One quantified metric for an investment's expected benefit.
CREATE TABLE metrics (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    name TEXT NOT NULL CHECK (length(trim(name)) > 0) CHECK (length(name) <= 120), -- required, not blank, up to 120 characters
    unit TEXT NOT NULL CHECK (length(trim(unit)) > 0) CHECK (length(unit) <= 50), -- required, not blank, up to 50 characters
    direction TEXT NOT NULL CHECK (direction IN ('higher', 'lower')), -- which way is better
    baseline REAL NOT NULL CHECK (typeof(baseline) = 'real'), -- required starting value, must be a number
    target REAL NOT NULL CHECK (typeof(target) = 'real'), -- required target value, must be a number
    target_date TEXT NOT NULL CHECK (target_date IS date(target_date)), -- required real date
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT -- benefit owner, a real user who cannot then be deleted
);

-- One dated reading recorded against a metric.
CREATE TABLE measurements (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    metric_id INTEGER NOT NULL REFERENCES metrics(id) ON DELETE RESTRICT, -- blocks deleting a metric that has readings
    date TEXT NOT NULL CHECK (date IS date(date)), -- required real date
    value REAL NOT NULL CHECK (typeof(value) = 'real'), -- required reading, must be a number
    UNIQUE (metric_id, date) -- one reading per metric per day
);

-- One financial benefit for an investment.
CREATE TABLE fin_benefits (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    type TEXT NOT NULL CHECK (type IN ('Cost saving', 'Cost avoidance', 'New revenue')), -- one of three types
    description TEXT NOT NULL CHECK (length(trim(description)) > 0) CHECK (length(description) <= 2000), -- required, not blank, up to 2000 characters
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0), -- required whole cents, more than zero
    amount REAL GENERATED ALWAYS AS (amount_cents / 100.0) VIRTUAL, -- euro, calculated, for display only
    realised_amount_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(realised_amount_cents) = 'integer' AND realised_amount_cents >= 0), -- whole cents, not negative
    realised_amount REAL GENERATED ALWAYS AS (realised_amount_cents / 100.0) VIRTUAL -- euro, calculated, for display only
);

-- One non-financial benefit for an investment.
CREATE TABLE nonfin_benefits (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    category TEXT NOT NULL CHECK (category IN ('Service improvement', 'Citizen or staff experience', 'Compliance', 'Risk reduction')), -- one of four categories
    description TEXT NOT NULL CHECK (length(trim(description)) > 0) CHECK (length(description) <= 2000) -- required, not blank, up to 2000 characters
);

-- One delivery phase for an investment.
CREATE TABLE phases (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    position INTEGER NOT NULL CHECK (typeof(position) = 'integer'), -- required display order, a whole number
    name TEXT NOT NULL CHECK (name IN ('Initiation', 'Design', 'Build', 'Test', 'Deploy', 'Close')), -- one of six phases
    planned_start TEXT NOT NULL CHECK (planned_start IS date(planned_start)), -- required real date
    planned_end TEXT NOT NULL CHECK (planned_end IS date(planned_end)), -- required real date
    forecast_start TEXT CHECK (forecast_start IS NULL OR forecast_start IS date(forecast_start)), -- empty or a real date
    forecast_end TEXT CHECK (forecast_end IS NULL OR forecast_end IS date(forecast_end)), -- empty or a real date
    actual_start TEXT CHECK (actual_start IS NULL OR actual_start IS date(actual_start)), -- empty or a real date
    actual_end TEXT CHECK (actual_end IS NULL OR actual_end IS date(actual_end)), -- empty or a real date
    status TEXT NOT NULL DEFAULT 'Not started' CHECK (status IN ('Not started', 'In progress', 'Complete')), -- one of three statuses
    UNIQUE (investment_id, name), -- each phase appears once per investment
    UNIQUE (id, investment_id), -- needed by the link from resources
    CHECK (planned_end >= planned_start), -- cannot end before it starts
    CHECK (forecast_end >= forecast_start), -- same, when both dates are filled in
    CHECK (actual_end >= actual_start) -- same, when both dates are filled in
);

-- One job type's total available capacity.
CREATE TABLE capacity_pool (
    role TEXT NOT NULL PRIMARY KEY CHECK (role IN ('Developer', 'Business Analyst', 'Project Manager', 'Architect', 'Tester', 'Change Manager')), -- one of six job types, listed once each
    ftes REAL NOT NULL CHECK (typeof(ftes) = 'real' AND ftes >= 0) -- required number, not negative
);

-- One staff requirement for a delivery phase.
CREATE TABLE resources (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE CASCADE, -- deleted along with its draft investment
    phase_id INTEGER NOT NULL, -- required, linked at the bottom of this table
    role TEXT NOT NULL REFERENCES capacity_pool(role) ON DELETE RESTRICT, -- must be a listed job type, which cannot then be deleted
    ftes REAL NOT NULL CHECK (typeof(ftes) = 'real' AND ftes > 0), -- required number, more than zero, fractions allowed
    FOREIGN KEY (phase_id, investment_id) REFERENCES phases(id, investment_id) ON DELETE CASCADE -- phase must belong to the same investment, deleted along with it
);

-- One post-go-live review of an investment.
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    investment_id INTEGER NOT NULL REFERENCES investments(id) ON DELETE RESTRICT, -- blocks deleting an investment that has reviews
    months_after INTEGER NOT NULL CHECK (months_after IN (6, 12)), -- 6 or 12 months after go-live
    review_date TEXT CHECK (review_date IS NULL OR review_date IS date(review_date)), -- empty until done, then a real date
    reviewer_id INTEGER REFERENCES users(id) ON DELETE RESTRICT, -- empty until done, then a real user, who cannot be deleted
    findings TEXT NOT NULL DEFAULT '' CHECK (length(findings) <= 2000), -- can be blank, up to 2000 characters
    lessons TEXT NOT NULL DEFAULT '' CHECK (length(lessons) <= 2000), -- can be blank, up to 2000 characters
    UNIQUE (investment_id, months_after) -- one 6-month and one 12-month review each
);

-- One audit-log entry: who changed what, and when.
CREATE TABLE audit (
    id INTEGER PRIMARY KEY, -- unique number assigned by SQLite
    ts TEXT NOT NULL CHECK (ts IS datetime(ts)), -- required real date and time, YYYY-MM-DD HH:MM:SS
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT, -- must be a real user, who cannot then be deleted
    user_name TEXT NOT NULL CHECK (length(trim(user_name)) > 0) CHECK (length(user_name) <= 120), -- required, not blank, up to 120 characters
    investment_id INTEGER REFERENCES investments(id) ON DELETE SET NULL, -- emptied if the draft is deleted, so the entry survives
    investment_name TEXT CHECK (length(investment_name) <= 120), -- optional, keeps deleted drafts recognisable
    area TEXT NOT NULL CHECK (length(trim(area)) > 0) CHECK (length(area) <= 500), -- required, not blank, up to 500 characters
    field TEXT NOT NULL CHECK (length(trim(field)) > 0) CHECK (length(field) <= 120), -- required, not blank, up to 120 characters
    old_value TEXT NOT NULL DEFAULT '' CHECK (length(old_value) <= 5000), -- can be blank, up to 5000 characters
    new_value TEXT NOT NULL DEFAULT '' CHECK (length(new_value) <= 5000) -- can be blank, up to 5000 characters
);

-- ON DELETE CASCADE cannot tell a draft from a submitted investment,
-- so this trigger refuses to delete any investment that is not a draft.
CREATE TRIGGER investments_delete_drafts_only
BEFORE DELETE ON investments
WHEN OLD.status <> 'Draft'
BEGIN
    SELECT RAISE(ABORT, 'Only draft investments can be deleted.');
END;

-- Approval decisions are a permanent record, so these two triggers
-- refuse any edit or delete of an approval_history row.
CREATE TRIGGER approval_history_no_update
BEFORE UPDATE ON approval_history
BEGIN
    SELECT RAISE(ABORT, 'Approval history cannot be changed.');
END;

CREATE TRIGGER approval_history_no_delete
BEFORE DELETE ON approval_history
BEGIN
    SELECT RAISE(ABORT, 'Approval history cannot be removed.');
END;
