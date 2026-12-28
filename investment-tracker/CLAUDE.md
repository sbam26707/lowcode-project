# IT Investment Tracker

Proof-of-concept web app for a large Irish public sector organisation to track IT
investments from business case through approval, delivery and benefits realisation.
All data is fictional. The specification is `IT-Investment-Tracker-Specification.md`.

## How to work with me
- Explain what you plan to change, in plain English, before editing more than one file.
- Make the smallest change that does the job. Don't refactor unrelated code.
- If a request conflicts with the specification or is unclear, ask before coding.
- After a change, tell me which files changed and how to check it in the browser.

## Always ask first
- Running `python seed.py`: it deletes `tracker.db` and everything entered in it.
- Changing the database schema. There are no migrations, so it means rebuilding the database.
- Adding a package, changing the tech stack, or deleting files.
- Committing or pushing to Git.

## Tech and layout
- Python, Flask, Jinja2 templates, plain CSS, built-in `sqlite3` (no SQLAlchemy).
- `app.py`: routes, validation, permissions, audit. `logic.py`: business rules.
  `db.py`: schema. `seed.py`: sample data.
- Run: `pip install -r requirements.txt`, then `flask run` (or `python app.py`).

## Code rules
- Every create, update or delete of investment data writes to the audit log with `audit()`.
- Check permissions on the server with `perms()`; hiding a button is not enough.
- Pass values to SQL with `?` placeholders. Never build them into the query string.
- Validate form input and show a clear error message.
- The approval stages are listed in both `db.py` and `logic.py`. Keep them identical.

## Database rules
- Every TEXT column has a CHECK on its maximum length (names 120, long text 2000).
  Add the same limit to LIMITS in `app.py` for any new form field.
- Dates are TEXT as YYYY-MM-DD, with CHECK (col IS date(col)). DD/MM/YYYY is for display only.
- Money is stored as INTEGER cents in columns ending `_cents`. Write only to those,
  converting with `dbm.cents()`. The euro columns without the suffix are read-only, for display.
- True/false is INTEGER NOT NULL with CHECK (col IN (0, 1)).
- ids are INTEGER PRIMARY KEY and assigned by the database. Never set them.

## Business rules (do not change unless I ask)
- Approval order: Head of Department, Portfolio Manager, Finance Director,
  CIO, Investment Board. Strictly in sequence.
- Submission needs at least one quantified metric, one phase and cost figures.
- RAG: Green under 7 days late, Amber 7 to 20, Red 21 or more.

## Look and accessibility
- Government-service style, light theme, desktop only.
- WCAG 2.1 AA: labelled fields, keyboard access, visible focus, sufficient contrast.
- Never show RAG by colour alone. Every chart has a data table or summary.
- Euro excluding VAT; dates shown as DD/MM/YYYY; financial year is January to December.

## Out of scope
Real login, programme hierarchy, file uploads, structured risk logs, mobile layouts,
dark theme, cloud hosting, external integrations.

## Done means
The demo script in `README.md` still passes. Automated tests are not required.
Update `README.md` if setup or behaviour changes.
