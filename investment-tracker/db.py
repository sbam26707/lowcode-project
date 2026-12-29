"""Database helpers (built-in sqlite3, no ORM).

The tables are created by tools/migrate.py from the files in schema/, never here.
"""
import os
import sqlite3
from decimal import ROUND_HALF_UP, Decimal

from flask import g

# The database file. Set DATABASE_PATH to use a different one.
DB_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.db"),
)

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


def get_connection(path=None):
    """Open the database. Every part of the app must get its connection here."""
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us write row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys without this
    return conn


# ------------------------------------------------------------------ investments
# These functions do not save on their own. The app saves (commits) at the end of
# each request, so a change and its audit entry are saved together or not at all.
def create_investment(conn, name, owner_id, description, created_at):
    """Add a draft investment and return its new id."""
    cur = conn.execute(
        "INSERT INTO investments (name, owner_id, description, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'Draft', ?, ?)",
        (name, owner_id, description, created_at, created_at),
    )
    return cur.lastrowid


def get_investment(conn, investment_id):
    """Return one investment with its owner's name, or None if it does not exist."""
    return conn.execute(
        "SELECT i.*, u.name AS owner_name FROM investments i JOIN users u ON u.id = i.owner_id "
        "WHERE i.id = ?",
        (investment_id,),
    ).fetchone()


def list_investments(conn):
    """Return every investment with its owner's name, in name order."""
    return conn.execute(
        "SELECT i.*, u.name AS owner_name FROM investments i JOIN users u ON u.id = i.owner_id "
        "ORDER BY i.name"
    ).fetchall()


def update_investment(conn, investment_id, name, description):
    """Change the name and description. Returns the id, or None if it does not exist."""
    cur = conn.execute(
        "UPDATE investments SET name = ?, description = ? WHERE id = ?",
        (name, description, investment_id),
    )
    return investment_id if cur.rowcount else None


def update_investment_plan(conn, investment_id, approach, scope, deliverables, assumptions,
                           dependencies, risks):
    """Change the six delivery plan fields. Returns the id, or None if it does not exist."""
    cur = conn.execute(
        "UPDATE investments SET approach = ?, scope = ?, deliverables = ?, assumptions = ?, "
        "dependencies = ?, risks = ? WHERE id = ?",
        (approach, scope, deliverables, assumptions, dependencies, risks, investment_id),
    )
    return investment_id if cur.rowcount else None


def delete_investment(conn, investment_id, user, deleted_at):
    """Delete a draft and record who deleted it. Returns the id, or None if it does not exist.

    The database refuses (sqlite3.IntegrityError) unless it is a draft. Whoever calls
    this must check permissions first.
    """
    investment = get_investment(conn, investment_id)
    if investment is None:
        return None
    # The delete empties the link in the draft's audit entries, so keep its name there first.
    conn.execute(
        "UPDATE audit SET investment_name = ? WHERE investment_id = ?",
        (investment["name"], investment_id),
    )
    conn.execute("DELETE FROM investments WHERE id = ?", (investment_id,))
    conn.execute(
        "INSERT INTO audit (ts, user_id, user_name, investment_name, area, field, old_value) "
        "VALUES (?, ?, ?, ?, 'Investment', 'deleted', ?)",
        (deleted_at, user["id"], user["name"], investment["name"], investment["name"]),
    )
    return investment_id


# ------------------------------------------------------------------ approval stages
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
        g.db = get_connection()
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()
