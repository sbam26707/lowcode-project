"""Database helpers and schema (built-in sqlite3, no ORM)."""
import os
import sqlite3
from decimal import ROUND_HALF_UP, Decimal

from flask import g

DB_PATH = os.environ.get(
    "TRACKER_DB",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "tracker.db"),
)

SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(name) <= 120),
    title TEXT NOT NULL CHECK (length(title) <= 120),
    grp TEXT NOT NULL CHECK (length(grp) <= 50),
    approver_stage INTEGER
);

CREATE TABLE investments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(name) <= 120) UNIQUE,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    description TEXT NOT NULL DEFAULT '' CHECK (length(description) <= 2000),
    status TEXT NOT NULL DEFAULT 'Draft' CHECK (length(status) <= 50),
    current_stage INTEGER,
    stage_entered TEXT CHECK (stage_entered IS date(stage_entered)),
    created_at TEXT NOT NULL CHECK (created_at IS date(created_at)),
    updated_at TEXT NOT NULL CHECK (updated_at IS date(updated_at)),
    strategic_statement TEXT NOT NULL DEFAULT '' CHECK (length(strategic_statement) <= 2000),
    strategic_tags TEXT NOT NULL DEFAULT '' CHECK (length(strategic_tags) <= 500),
    approach TEXT NOT NULL DEFAULT '' CHECK (length(approach) <= 2000),
    scope TEXT NOT NULL DEFAULT '' CHECK (length(scope) <= 2000),
    deliverables TEXT NOT NULL DEFAULT '' CHECK (length(deliverables) <= 2000),
    assumptions TEXT NOT NULL DEFAULT '' CHECK (length(assumptions) <= 2000),
    dependencies TEXT NOT NULL DEFAULT '' CHECK (length(dependencies) <= 2000),
    risks TEXT NOT NULL DEFAULT '' CHECK (length(risks) <= 2000)
);

CREATE TABLE approvals (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    stage INTEGER NOT NULL,
    stage_name TEXT NOT NULL CHECK (length(stage_name) <= 120),
    approver_id INTEGER REFERENCES users(id),
    status TEXT NOT NULL DEFAULT 'Not yet reached' CHECK (length(status) <= 50),
    decision_date TEXT CHECK (decision_date IS date(decision_date)),
    comments TEXT NOT NULL DEFAULT '' CHECK (length(comments) <= 2000),
    conditions TEXT NOT NULL DEFAULT '' CHECK (length(conditions) <= 2000),
    UNIQUE (investment_id, stage)
);

CREATE TABLE approval_history (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    stage INTEGER NOT NULL,
    stage_name TEXT NOT NULL CHECK (length(stage_name) <= 120),
    approver_id INTEGER,
    approver_name TEXT CHECK (length(approver_name) <= 120),
    decision TEXT NOT NULL CHECK (length(decision) <= 50),
    decision_date TEXT NOT NULL CHECK (decision_date IS date(decision_date)),
    comments TEXT NOT NULL DEFAULT '' CHECK (length(comments) <= 2000),
    conditions TEXT NOT NULL DEFAULT '' CHECK (length(conditions) <= 2000)
);

CREATE TABLE costs (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    fy INTEGER NOT NULL,
    budget_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(budget_cents) = 'integer' AND budget_cents >= 0),
    budget REAL GENERATED ALWAYS AS (budget_cents / 100.0) VIRTUAL,
    actual_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(actual_cents) = 'integer' AND actual_cents >= 0),
    actual REAL GENERATED ALWAYS AS (actual_cents / 100.0) VIRTUAL,
    forecast_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(forecast_cents) = 'integer' AND forecast_cents >= 0),
    forecast REAL GENERATED ALWAYS AS (forecast_cents / 100.0) VIRTUAL,
    UNIQUE (investment_id, fy)
);

CREATE TABLE fin_benefits (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    type TEXT NOT NULL CHECK (length(type) <= 50),
    description TEXT NOT NULL CHECK (length(description) <= 2000),
    amount_cents INTEGER NOT NULL CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
    amount REAL GENERATED ALWAYS AS (amount_cents / 100.0) VIRTUAL,
    realised_amount_cents INTEGER NOT NULL DEFAULT 0 CHECK (typeof(realised_amount_cents) = 'integer' AND realised_amount_cents >= 0),
    realised_amount REAL GENERATED ALWAYS AS (realised_amount_cents / 100.0) VIRTUAL
);

CREATE TABLE nonfin_benefits (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    category TEXT NOT NULL CHECK (length(category) <= 120),
    description TEXT NOT NULL CHECK (length(description) <= 2000)
);

CREATE TABLE metrics (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    name TEXT NOT NULL CHECK (length(name) <= 120),
    unit TEXT NOT NULL CHECK (length(unit) <= 50),
    direction TEXT NOT NULL CHECK (length(direction) <= 50),
    baseline REAL NOT NULL,
    target REAL NOT NULL,
    target_date TEXT NOT NULL CHECK (target_date IS date(target_date)),
    owner_id INTEGER REFERENCES users(id)
);

CREATE TABLE measurements (
    id INTEGER PRIMARY KEY,
    metric_id INTEGER NOT NULL REFERENCES metrics(id),
    date TEXT NOT NULL CHECK (date IS date(date)),
    value REAL NOT NULL
);

CREATE TABLE phases (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    position INTEGER NOT NULL,
    name TEXT NOT NULL CHECK (length(name) <= 120),
    planned_start TEXT NOT NULL CHECK (planned_start IS date(planned_start)),
    planned_end TEXT NOT NULL CHECK (planned_end IS date(planned_end)),
    forecast_start TEXT CHECK (forecast_start IS date(forecast_start)),
    forecast_end TEXT CHECK (forecast_end IS date(forecast_end)),
    actual_start TEXT CHECK (actual_start IS date(actual_start)),
    actual_end TEXT CHECK (actual_end IS date(actual_end)),
    status TEXT NOT NULL DEFAULT 'Not started' CHECK (length(status) <= 50)
);

CREATE TABLE resources (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    phase_id INTEGER NOT NULL REFERENCES phases(id),
    role TEXT NOT NULL CHECK (length(role) <= 120),
    ftes REAL NOT NULL
);

CREATE TABLE capacity_pool (
    role TEXT NOT NULL CHECK (length(role) <= 120) PRIMARY KEY,
    ftes REAL NOT NULL
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    investment_id INTEGER NOT NULL REFERENCES investments(id),
    months_after INTEGER NOT NULL,
    review_date TEXT CHECK (review_date IS date(review_date)),
    reviewer_id INTEGER REFERENCES users(id),
    findings TEXT NOT NULL DEFAULT '' CHECK (length(findings) <= 2000),
    lessons TEXT NOT NULL DEFAULT '' CHECK (length(lessons) <= 2000)
);

CREATE TABLE audit (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL CHECK (ts IS datetime(ts)),
    user_id INTEGER,
    user_name TEXT NOT NULL CHECK (length(user_name) <= 120),
    investment_id INTEGER,
    area TEXT NOT NULL CHECK (length(area) <= 500),
    field TEXT NOT NULL CHECK (length(field) <= 120),
    old_value TEXT NOT NULL DEFAULT '' CHECK (length(old_value) <= 5000),
    new_value TEXT NOT NULL DEFAULT '' CHECK (length(new_value) <= 5000)
);
"""

STAGES = [
    (1, "Business Case"),
    (2, "Portfolio Manager review"),
    (3, "Finance Sign-off"),
    (4, "Technical / Architecture Review"),
    (5, "Investment Board"),
]


def cents(euros):
    """Euros to whole cents, using Decimal so no float error creeps in."""
    return int((Decimal(str(euros)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def connect(path=None):
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn):
    conn.executescript(SCHEMA)


def create_approval_rows(conn, investment_id):
    """Create the five fixed approval stage records for a new investment."""
    for stage, name in STAGES:
        approver = conn.execute(
            "SELECT id FROM users WHERE approver_stage = ?", (stage,)
        ).fetchone()
        conn.execute(
            "INSERT INTO approvals (investment_id, stage, stage_name, approver_id, status) "
            "VALUES (?, ?, ?, ?, 'Not yet reached')",
            (investment_id, stage, name, approver["id"] if approver else None),
        )


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()
