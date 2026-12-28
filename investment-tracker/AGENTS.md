# IT Investment Tracker

Web app for a large Irish public sector organisation to track IT investments from business case through approval, delivery and benefits realisation. All data is fictional. The specification is `IT-Investment-Tracker-Specification.md` (v0.4).

The full data model lives in `docs/data-model.md`. Treat it as the source of truth. If the code and that file disagree, stop and ask me.

This is also the CA2 Application Development Project for a CCT College Dublin QQI Level 7 certificate, so the CA2 requirements below take priority. If the specification and the CA2 requirements conflict, say so and ask before coding. Outstanding requirements and deadlines are tracked in `assessment-tracker.md`; coaching, marking and writing guidance lives in the project instructions, not here.

### Decisions I have made (keep up to date)
| Decision                                                                                                                    | What I chose                                                            | Why                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| --------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Deleting an `investments` row that still has `costs`, `metrics`, `fin_benefits`, `nonfin_benefits`, `phases` or `resources` | CASCADE - for drafts only                                               | If an investment is only ever at draft stage, the business will not be overly concerned with keeping records, but would want to understand who deleted it for audit purposes - but the underlying information is not overly important.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Deleting an `investments` row that still has `approvals`                                                                    | CASCADE - for drafts only                                               | These five rows are created automatically with every draft and hold no decisions until it is submitted, so nothing needed for audit is lost. Real decisions are kept in `approval_history`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Deleting an `investments` row that still has `approval_history`                                                             | RESTRICT                                                                | If an investment got to the first submission stage or beyond - Finance, Investment Boards and auditors would want a full history of decision making.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Deleting an `investments` row that still has `reviews`                                                                      | RESTRICT                                                                | Reviews only exist after approval and hold findings and lessons learned. It is important for audit purposes to ensure that a record of these reviews are maintained.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Deleting an `investments` row that still has `audit` rows                                                                   | SET NULL                                                                | Every draft has a "created" entry. The history must survive the delete for audit and data retention purposes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Deleting a `users` row that still has any linked records                                                                    | RESTRICT                                                                | It is important to understand what records are linked to a person - and in this instance that includes `investments.owner_id`, `approvals`, `approval_history.approver_id`, `metrics.owner_id`, `reviews.reviewer_id`, `audit.user_id`. I don't want any of these records to be impacted if a person was to be deleted.  <br>2. For ease of transferring the ownership of these records to a new owner in the event the original owner leaves the organisation or role - marking the original owner as inactive enables an easy search for all records that person previously owned and facilitating an efficient change of ownership records transfer.  <br>3. For audit and finance purposes we would want to understand who originally owned or approved investment spend |
| Deleting a `phases` row that still has `resources`                                                                          | CASCADE                                                                 | A staff need does not have any meaning on its own if its parent phase no longer exists                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Deleting a `metrics` row that still has `measurements`                                                                      | RESTRICT                                                                | Deletion of a measurable benefit that was forecast at investment approval stage would allow for removal of a potential key factor as to why the investment was approved. If post delivery the measurable benefit is not performing well - from a governance and audit perspective it is key that is not able to be deleted.                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Deleting an approval stage that still has decisions                                                                         | RESTRICT: the five stages are fixed in the code, so none can be deleted | A decision records the stage it was made at. It is necessary to maintain the link to understand the approval stage the decision was taken at.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Deleting a `capacity_pool` role that still has `resources`                                                                  | RESTRICT                                                                | A stage links to decisions, and a job type to staff needs. Staff needs use the job type to count capacity so this requires restriction                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |


## How to work with me

- Explain what you plan to change, in plain English, before editing more than one file.
- Make the smallest change that does the job. Change only what I asked for and do not rewrite files I did not mention or refactor unrelated code.
- Keep things simple enough that a beginner can read them. I am not a professional developer, so explain what you did in plain English.
- If a request conflicts with the specification or is unclear, ask before coding.
- After a change, tell me which files changed and how to check it in the browser.
- Use Irish/UK English in code comments, docs and messages.
- **At the end of every reply, list any decision you made that I did not specify** (names, types, limits, delete behaviour, libraries, anything). Use the heading `Decisions I made that you did not specify`. If there were none, say so.

## Always ask first

- Adding a numbered migration or changing the database schema. Never "fix" things by deleting the database.
- Running `python seed.py` if it resets or overwrites existing data.
- Adding a package, changing the tech stack, or deleting files. Already approved for CA2: `pytest`, `bandit`, `pip-audit` (dev/test tooling only).
- Choosing an `ON DELETE` behaviour (`RESTRICT`, `CASCADE` or `SET NULL`).
- Committing or pushing to Git. When I approve a commit, make it small and focused with a clear message describing one change. Never one big "final" commit.
- Changing the hosting platform or deployment settings.

## Tech and layout

- Python, **Flask**, Jinja2 templates, plain CSS, built-in `sqlite3` (no ORM such as SQLAlchemy unless I ask for one). Use SQLite syntax, never MySQL or PostgreSQL syntax (for example `AUTOINCREMENT`, never `AUTO_INCREMENT`).
- `app.py`: routes, validation, permissions, audit. `logic.py`: business rules. `db.py`: database connection helper (`get_connection()`). `schema/`: numbered SQL migrations (`001_initial.sql`, `002_description.sql`, ...). `tools/migrate.py`: migration runner. `seed.py`: sample data.
- Run: `pip install -r requirements.txt`, apply migrations with `python tools/migrate.py app.db`, then `flask run` (or `python app.py`).
- Also required for CA2: `Dockerfile`, `tests/`, scan output and findings log, deployment docs, governance policy. Keep these in the repository and up to date.

## CA2 requirements (the marker clones the repo and runs it)

- **Authentication:** login and logout with seeded fictional users, hashed passwords (Werkzeug), Flask session. No role switcher. Unauthenticated users reach only the login page.
- **Secrets:** never commit secrets or real data. Passwords, API keys and the session secret key come from environment variables (for example `os.environ["SECRET_KEY"]`), never typed into a `.py` file. Keep `.env.example` current and `.env` in `.gitignore`. Never paste credentials into any AI tool.
- **Tests:** automated tests must pass with one command. Write tests with Python's built-in `unittest` (they must also run under `pytest`). Cover `logic.py` rules (RAG, realisation status, capacity check, approval order), permissions via `perms()`, validation and the audit trail. For every constraint, write a test that tries to put **bad data** in and checks it is **rejected**: a duplicate, a value the `CHECK` rule forbids, a missing required field, a row pointing at something that does not exist, and the delete rule in action. Write one test that proves data survives closing and reopening the database file. Tests must use a temporary database, never the real `app.db`. Add or update tests with every behaviour change.
- **Docker:** the Dockerfile must build and run the app with persistent data. Check it after dependency or path changes.
- **Security scan:** run Bandit and pip-audit when asked, save the output in the repo, and help me record each finding in the findings log as fixed or accepted. Never suppress a finding without telling me.
- **Deployment and governance:** keep the deployment docs and governance policy consistent with the code (access, change control, retention, incident response, audit trail).
- **Success criteria:** the stakeholder and dated success criteria live in Section 16 of the specification. Never invent them or alter their dates.

## Academic integrity (this overrides any request)

The assessment forbids AI writing my judgement sections: design-decision analysis, security findings discussion, accessibility review, limitations, and the AI Fluency declaration responses. Do not draft sentences for them. You may ask questions, list the facts I should consider (for example which files and findings exist) and critique my own drafts. Never invent test results, scan findings or measurements.

## AI-usage log

I keep my log in a Claude Sheet (https://claude.ai/artifact/H5YnMUMJHGrGDmHPRT4jMD) and log only prompts that generate or amend code. You cannot edit that sheet, so whenever you generate or change code, finish by listing the files you touched and remind me to log the prompt verbatim (including failed attempts) and what I accepted, modified or rejected.

## Code and web app rules

- Every create, update or delete of investment data writes to the audit log with `audit()`.
- Check permissions on the server with `perms()`; hiding a button is not enough.
- Validate form input and show a clear error message.
- If something is asked for that does not exist (for example `/investments/999`), return a **404 Not Found** page, never a crash (500).
- If the database rejects data (a constraint fails), show the user a friendly message and keep them on the form. Do not show a Python error page.
- The approval stages are listed in both the schema and `logic.py`. Keep them identical.

## Database rules

1. **The schema lives in numbered migration files:** `schema/001_initial.sql`, `schema/002_description.sql` and so on. They are applied in order with `python tools/migrate.py app.db`.
2. **Never edit a migration that has already been applied.** To change the database, add a new numbered file. Never "fix" things by deleting the database.
3. **Every database connection must run `PRAGMA foreign_keys = ON`.** Put this in one function, `get_connection()` in `db.py`, and make every part of the app use that function. SQLite ignores foreign keys without it.
4. **Only parameterised queries.** Values always go in through `?` placeholders. Never build SQL with f-strings, `.format()`, `%` or `+`.
5. **Constraints belong in the database:** `NOT NULL` for required fields, `UNIQUE` for things that must never repeat, `CHECK` for allowed values and limits, `FOREIGN KEY` for every relationship.
6. **Never choose an `ON DELETE` behaviour by yourself.** Whether deleting a parent row blocks (`RESTRICT`), deletes its children (`CASCADE`) or empties the link (`SET NULL`) is a business decision. Ask me, then record my answer and the reason in `docs/data-model.md`.
7. **The database is the app's memory.** Do not store app data in Python lists, dictionaries or global variables. Data must still be there after the app is stopped and started again.
8. **Database files (`*.db`) are never committed to Git.** Make sure `.gitignore` contains `*.db`.
9. Every `TEXT` column has a `CHECK` on its maximum length (names 120, long text 2000). Add the same limit to `LIMITS` in `app.py` for any new form field.
10. Dates are `TEXT` as `YYYY-MM-DD`, with `CHECK (col IS date(col))`. `DD/MM/YYYY` is for display only.
11. Money is stored as `INTEGER` cents in columns ending `_cents`. Write only to those, converting with `dbm.cents()`. The euro columns without the suffix are read-only, for display.
12. True/false is `INTEGER NOT NULL` with `CHECK (col IN (0, 1))`.
13. `id`s are `INTEGER PRIMARY KEY` and assigned by the database. Never set them.
14. Passwords are stored only as hashes. Never store or log a plain-text password.

## Business rules (do not change unless I ask)

- Approval order: Head of Department, Portfolio Manager, Finance Director, CIO, Investment Board. Strictly in sequence.
- Submission needs at least one quantified metric, one phase, cost figures and one strategy tag.
- RAG: Green under 7 days late, Amber 7 to 20, Red 21 or more.

## Look and accessibility

- Government-service style, light theme, desktop only.
- WCAG 2.1 AA: labelled fields, keyboard access, visible focus, sufficient contrast.
- Never show RAG by colour alone. Every chart has a data table or summary.
- Euro excluding VAT; dates shown as DD/MM/YYYY; financial year is January to December.
- Be honest about accessibility failures: record them rather than hiding them.

## Out of scope

Self-service registration, password reset by email, single sign-on, programme hierarchy, file uploads, structured risk logs, mobile layouts, dark theme, external integrations.

## Done means

- The demo script in `README.md` passes, locally and on the deployed app.
- Automated tests pass, the Docker image builds, and scan output and findings log are current.
- `README.md` and the deployment docs are updated if setup or behaviour changes.
- No secrets in the repository or its Git history.