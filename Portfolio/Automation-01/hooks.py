"""Webhook handler for automation #1: overdue approval digest.

POST /hooks/overdue-digest takes one approver and their overdue items and
returns a reference number and a ready-to-send email.
Uses only Flask 3.x and the standard library.
"""
import hmac
import os
import re
import sqlite3
from contextlib import closing
from datetime import date
from html import escape

from flask import Blueprint, Flask, jsonify, request

bp = Blueprint("hooks", __name__)

EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
MAX_NAME, MAX_EMAIL, MAX_TITLE, MAX_ITEMS = 100, 254, 200, 100
MAX_BODY = 64 * 1024
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook_refs.db")


def next_reference():
    """OD-YYYYMMDD-NNNN. SQLite keeps the counter safe across restarts."""
    day = date.today().strftime("%Y%m%d")
    with closing(sqlite3.connect(DB_PATH, timeout=10)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS refs (day TEXT PRIMARY KEY, n INTEGER)")
        db.execute(
            "INSERT INTO refs VALUES (?, 1) ON CONFLICT(day) DO UPDATE SET n = n + 1",
            (day,),
        )
        n = db.execute("SELECT n FROM refs WHERE day = ?", (day,)).fetchone()[0]
    return f"OD-{day}-{n:04d}"


def check_text(data, key, limit, errors, label=None):
    label = label or key
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} is required")
        return ""
    value = value.strip()
    if len(value) > limit:
        errors.append(f"{label} must be {limit} characters or fewer")
    elif not value.isprintable():
        errors.append(f"{label} must not contain line breaks or control characters")
    return value


def validate(data):
    errors = []
    name = check_text(data, "approver_name", MAX_NAME, errors)
    email = check_text(data, "recipient_email", MAX_EMAIL, errors)
    if email and not EMAIL_RE.fullmatch(email):
        errors.append("recipient_email is not a valid email address")

    link = data.get("approval_link")
    if not isinstance(link, str) or not link.startswith(("http://", "https://")):
        errors.append("approval_link must start with http:// or https://")

    items, clean = data.get("items"), []
    if not isinstance(items, list) or not items:
        errors.append("items must be a non-empty list")
    elif len(items) > MAX_ITEMS:
        errors.append(f"items must contain {MAX_ITEMS} entries or fewer")
    else:
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                errors.append(f"items[{i}] must be an object")
                continue
            title = check_text(item, "investment_name", MAX_TITLE, errors, f"items[{i}].investment_name")
            stage = check_text(item, "stage_name", MAX_NAME, errors, f"items[{i}].stage_name")
            days = item.get("days_waiting")
            # type() rather than isinstance(): True must not count as 1
            if type(days) is not int or not 0 <= days <= 36500:
                errors.append(f"items[{i}].days_waiting must be a whole number")
                continue
            clean.append({"investment_name": title, "stage_name": stage, "days_waiting": days})

    return errors, name, email, link, clean


def build_email(reference, name, link, items):
    items = sorted(items, key=lambda x: x["days_waiting"], reverse=True)
    oldest = items[0]["days_waiting"]
    noun = "item" if len(items) == 1 else "items"
    subject = f"[{reference}] {len(items)} approval {noun} overdue (oldest {oldest} days)"
    rows = "".join(
        "<tr><td>{}</td><td>{}</td><td align='right'>{}</td></tr>".format(
            escape(x["investment_name"]), escape(x["stage_name"]), x["days_waiting"]
        )
        for x in items
    )
    html = (
        f"<p>Dear {escape(name)},</p>"
        f"<p>You have {len(items)} approval {noun} waiting more than a week:</p>"
        "<table border='1' cellpadding='6' cellspacing='0'>"
        "<tr><th>Investment</th><th>Stage</th><th>Days waiting</th></tr>"
        f"{rows}</table>"
        f"<p><a href=\"{escape(link)}\">Open the Approval tab</a></p>"
        f"<p>Reference: {reference}</p>"
    )
    return subject, html, oldest


def error(status, *messages):
    return jsonify(errors=list(messages)), status


@bp.post("/hooks/overdue-digest")
def overdue_digest():
    secret = os.environ.get("HOOK_SECRET")
    if secret:
        sent = request.headers.get("X-Hook-Secret", "")
        if not hmac.compare_digest(sent.encode(), secret.encode()):
            return error(401, "missing or wrong X-Hook-Secret header")

    if request.content_length and request.content_length > MAX_BODY:
        return error(413, "request body is too large")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error(400, "body must be a JSON object sent as application/json")

    errors, name, email, link, items = validate(data)
    if errors:
        return error(400, *errors)

    reference = next_reference()
    subject, html, oldest = build_email(reference, name, link, items)
    return jsonify(
        reference=reference,
        recipient_email=email,
        subject=subject,
        html=html,
        item_count=len(items),
        oldest_days=oldest,
    )


if __name__ == "__main__":
    # Runs the hook on its own, so a tunnel never exposes the rest of the app.
    app = Flask(__name__)
    app.register_blueprint(bp)
    app.run(host="127.0.0.1", port=5001)
