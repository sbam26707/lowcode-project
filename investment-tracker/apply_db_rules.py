"""One-off upgrade: apply the database rules to the IT Investment Tracker.

Stop the app, put this file in the project folder (next to app.py) and run:
    python apply_db_rules.py
It edits db.py, app.py and seed.py and converts tracker.db, keeping your data.
Originals are copied to a backup folder first. If anything does not match what
it expects, it stops without changing your files or database.
"""
import os
import re
import shutil
import sqlite3
import sys
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
LONG, NAME, SHORT = 2000, 120, 50


def text(col, limit, null=False, default=None):
    d = f" DEFAULT '{default}'" if default is not None else ""
    return f"{col} TEXT{'' if null else ' NOT NULL'}{d} CHECK (length({col}) <= {limit})"


def day(col, null=False, fn="date"):
    return f"{col} TEXT{'' if null else ' NOT NULL'} CHECK ({col} IS {fn}({col}))"


def money(col, test=">= 0", default=True):
    """Stored whole cents, plus a read-only euro column so existing screens still work."""
    d = " DEFAULT 0" if default else ""
    return (f"{col}_cents INTEGER NOT NULL{d} CHECK (typeof({col}_cents) = 'integer' AND {col}_cents {test}),\n"
            f"    {col} REAL GENERATED ALWAYS AS ({col}_cents / 100.0) VIRTUAL")


def ref(col, table, null=False):
    return f"{col} INTEGER{'' if null else ' NOT NULL'} REFERENCES {table}(id)"


ID = "id INTEGER PRIMARY KEY"
TABLES = {
    "users": [ID, text("name", NAME), text("title", NAME), text("grp", SHORT), "approver_stage INTEGER"],
    "investments": [
        ID, text("name", NAME) + " UNIQUE", ref("owner_id", "users"), text("description", LONG, default=""),
        text("status", SHORT, default="Draft"), "current_stage INTEGER", day("stage_entered", True),
        day("created_at"), day("updated_at"), text("strategic_statement", LONG, default=""),
        text("strategic_tags", 500, default=""),
        *[text(c, LONG, default="") for c in
          ("approach", "scope", "deliverables", "assumptions", "dependencies", "risks")]],
    "approvals": [
        ID, ref("investment_id", "investments"), "stage INTEGER NOT NULL", text("stage_name", NAME),
        ref("approver_id", "users", True), text("status", SHORT, default="Not yet reached"),
        day("decision_date", True), text("comments", LONG, default=""), text("conditions", LONG, default=""),
        "UNIQUE (investment_id, stage)"],
    "approval_history": [
        ID, ref("investment_id", "investments"), "stage INTEGER NOT NULL", text("stage_name", NAME),
        "approver_id INTEGER", text("approver_name", NAME, True), text("decision", SHORT), day("decision_date"),
        text("comments", LONG, default=""), text("conditions", LONG, default="")],
    "costs": [
        ID, ref("investment_id", "investments"), "fy INTEGER NOT NULL",
        money("budget"), money("actual"), money("forecast"), "UNIQUE (investment_id, fy)"],
    "fin_benefits": [
        ID, ref("investment_id", "investments"), text("type", SHORT), text("description", LONG),
        money("amount", "> 0", False), money("realised_amount")],
    "nonfin_benefits": [ID, ref("investment_id", "investments"), text("category", NAME),
                        text("description", LONG)],
    "metrics": [
        ID, ref("investment_id", "investments"), text("name", NAME), text("unit", SHORT),
        text("direction", SHORT), "baseline REAL NOT NULL", "target REAL NOT NULL", day("target_date"),
        ref("owner_id", "users", True)],
    "measurements": [ID, ref("metric_id", "metrics"), day("date"), "value REAL NOT NULL"],
    "phases": [
        ID, ref("investment_id", "investments"), "position INTEGER NOT NULL", text("name", NAME),
        day("planned_start"), day("planned_end"), day("forecast_start", True), day("forecast_end", True),
        day("actual_start", True), day("actual_end", True), text("status", SHORT, default="Not started")],
    "resources": [ID, ref("investment_id", "investments"), ref("phase_id", "phases"), text("role", NAME),
                  "ftes REAL NOT NULL"],
    "capacity_pool": [text("role", NAME) + " PRIMARY KEY", "ftes REAL NOT NULL"],
    "reviews": [
        ID, ref("investment_id", "investments"), "months_after INTEGER NOT NULL", day("review_date", True),
        ref("reviewer_id", "users", True), text("findings", LONG, default=""), text("lessons", LONG, default="")],
    "audit": [
        ID, day("ts", fn="datetime"), "user_id INTEGER", text("user_name", NAME), "investment_id INTEGER",
        text("area", 500), text("field", NAME), text("old_value", 5000, default=""),
        text("new_value", 5000, default="")],
}

SCHEMA = "\n" + "\n".join(
    f"CREATE TABLE {t} (\n    " + ",\n    ".join(cols) + "\n);\n" for t, cols in TABLES.items())

CENTS_FN = '''def cents(euros):
    """Euros to whole cents, using Decimal so no float error creeps in."""
    return int((Decimal(str(euros)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def connect(path=None):'''

GUARDS = '''# ------------------------------------------------------------------ input limits
LIMITS = {"name": 120, "description": 2000, "statement": 2000, "approach": 2000, "scope": 2000,
          "deliverables": 2000, "assumptions": 2000, "dependencies": 2000, "risks": 2000,
          "comments": 2000, "conditions": 2000, "findings": 2000, "lessons": 2000,
          "unit": 50, "other_tag": 120}


@app.before_request
def check_lengths():
    # the two overview forms have their own checks, which keep what was typed
    if request.method != "POST" or request.endpoint in ("investment_new", "save_overview"):
        return
    errors = [f"{k.replace('_', ' ').capitalize()} must be {n} characters or fewer."
              for k, n in LIMITS.items() if len(form_str(k)) > n]
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(request.referrer or url_for("dashboard"))


@app.errorhandler(sqlite3.IntegrityError)
@app.errorhandler(OverflowError)
def rejected_by_database(exc):
    if "db" in g:
        g.db.rollback()
    flash("That could not be saved because a value is not allowed. Check your entries.", "error")
    return redirect(request.referrer or url_for("dashboard"))


@app.after_request'''


class Mismatch(Exception):
    pass


def swap(src, old, new, count=1):
    """Replace old with new, ignoring differences in spacing; insist on the expected number of matches."""
    pattern = r"\s+".join(re.escape(part) for part in old.split())
    out, n = re.subn(pattern, lambda _: new, src)
    if n != count:
        raise Mismatch(f"expected {count} match(es) but found {n} for:\n  {old}")
    return out


def edit_db(s):
    s, n = re.subn(r'SCHEMA = """.*?"""', lambda _: f'SCHEMA = """{SCHEMA}"""', s, flags=re.S)
    if n != 1:
        raise Mismatch("could not find SCHEMA in db.py")
    s = swap(s, "import sqlite3", "import sqlite3\nfrom decimal import ROUND_HALF_UP, Decimal")
    return swap(s, "def connect(path=None):", CENTS_FN)


def edit_app(s):
    s = swap(s, "import re", "import re\nimport sqlite3")
    s = swap(s, "@app.after_request", GUARDS)
    s = swap(s, 'variance=c["f"] - c["b"],', 'variance=round(c["f"] - c["b"], 2),')
    s = swap(s, 'tot["variance"] = tot["forecast"] - tot["budget"]',
             'tot["variance"] = round(tot["forecast"] - tot["budget"], 2)')
    s = swap(s, 't["variance"] = t["forecast"] - t["budget"]',
             't["variance"] = round(t["forecast"] - t["budget"], 2)')
    s = swap(s, "UPDATE costs SET budget=?, actual=?, forecast=? WHERE id=?",
             "UPDATE costs SET budget_cents=?, actual_cents=?, forecast_cents=? WHERE id=?")
    s = swap(s, '(new["budget"], new["actual"], new["forecast"], existing["id"])',
             '(*[dbm.cents(new[k]) for k in ("budget", "actual", "forecast")], existing["id"])')
    s = swap(s, "INSERT INTO costs (investment_id,fy,budget,actual,forecast)",
             "INSERT INTO costs (investment_id,fy,budget_cents,actual_cents,forecast_cents)")
    s = swap(s, '(iid, fy, new["budget"], new["actual"], new["forecast"])',
             '(iid, fy, *[dbm.cents(new[k]) for k in ("budget", "actual", "forecast")])')
    s = swap(s, "INSERT INTO fin_benefits (investment_id,type,description,amount)",
             "INSERT INTO fin_benefits (investment_id,type,description,amount_cents)")
    s = swap(s, "(iid, t, desc, amount))", "(iid, t, desc, dbm.cents(amount)))")
    return swap(s, 'run("UPDATE fin_benefits SET realised_amount=? WHERE id=?", (val, bid))',
                'run("UPDATE fin_benefits SET realised_amount_cents=? WHERE id=?", (dbm.cents(val), bid))')


def edit_seed(s):
    s = swap(s, "INSERT INTO costs (investment_id,fy,budget,actual,forecast)",
             "INSERT INTO costs (investment_id,fy,budget_cents,actual_cents,forecast_cents)")
    s = swap(s, "(iid, fy, b, a, f))", "(iid, fy, dbm.cents(b), dbm.cents(a), dbm.cents(f)))")
    s = swap(s, "(investment_id,type,description,amount,realised_amount)",
             "(investment_id,type,description,amount_cents,realised_amount_cents)")
    return swap(s, "(iid, t, desc, amt, real))", "(iid, t, desc, dbm.cents(amt), dbm.cents(real)))")


def cents(v):
    return int((Decimal(str(v)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def convert(old_path, new_path):
    """Copy every row into a new database built with the new rules."""
    old, new = sqlite3.connect(old_path), sqlite3.connect(new_path)
    old.row_factory = sqlite3.Row
    try:
        new.executescript(SCHEMA)
        names = {r[0] for r in old.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        extra = [r[0] for r in old.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('index','view','trigger') AND sql IS NOT NULL")]
        if names != set(TABLES) or extra:
            raise Mismatch(f"the database has different tables or extras: {sorted(names ^ set(TABLES)) + extra}")
        for table in TABLES:
            for r in old.execute(f"SELECT * FROM {table}"):
                row = dict(r)
                for c in ("budget", "actual", "forecast", "amount", "realised_amount"):
                    if c in row:
                        row[f"{c}_cents"] = cents(row.pop(c))
                try:
                    new.execute(f"INSERT INTO {table} ({','.join(row)}) VALUES ({','.join('?' * len(row))})",
                                list(row.values()))
                except sqlite3.Error as e:
                    raise Mismatch(f"{table} row {dict(r).get('id', dict(r).get('role'))} breaks a rule: {e}")
        if new.execute("PRAGMA foreign_key_check").fetchone():
            raise Mismatch("some rows point to records that do not exist")
        new.commit()
    finally:
        old.close()
        new.close()


def main():
    db_path = Path(os.environ.get("TRACKER_DB", HERE / "tracker.db"))
    temp = db_path.with_name(db_path.name + ".new")
    try:
        if "budget_cents" in (HERE / "db.py").read_text(encoding="utf-8"):
            sys.exit("These changes are already in db.py. Nothing to do.")
        edited = {name: fn((HERE / name).read_text(encoding="utf-8"))
                  for name, fn in (("db.py", edit_db), ("app.py", edit_app), ("seed.py", edit_seed))}
        backup = HERE / f"backup-{datetime.now():%Y%m%d-%H%M%S}"
        backup.mkdir()
        for name in edited:
            shutil.copy2(HERE / name, backup / name)
        if db_path.exists():
            shutil.copy2(db_path, backup / db_path.name)
            temp.unlink(missing_ok=True)
            convert(db_path, temp)
            temp.replace(db_path)
    except (Mismatch, OSError, sqlite3.Error) as e:
        temp.unlink(missing_ok=True)
        sys.exit(f"Stopped. Your files and database are unchanged.\n{e}")
    for name, src in edited.items():
        (HERE / name).write_text(src, encoding="utf-8")
    print(f"Done. Originals are in {backup.name}. Now start the app and run the demo script.")


if __name__ == "__main__":
    main()
