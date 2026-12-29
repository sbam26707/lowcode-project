# AI-usage log: IT Investment Tracker

This log is a graded part of CA2. It feeds the AI Fluency declaration (Delegation, Description, Discernment, Diligence). Add an entry every time AI does something meaningful for your project, including the times it got things wrong. Paste prompts **exactly** as you typed them.

## Tools I used

| Tool | Version or plan | What I used it for |
|---|---|---|
| Claude Code (desktop app) | Claude Opus 5.6, [TO FILL IN: free / paid] | Database schema and data model updates |

## Log entries

Copy the block below for each entry.

---

### Entry [N]: [short title]

- **Date:** [YYYY-MM-DD]
- **Tool:** [tool and model, if shown]
- **Task (why I used AI here):** [what you delegated, and why you chose AI for it]
- **Prompt (verbatim):**

  ```text
  [paste the exact prompt]
  ```

- **What it produced:** [files changed or created, in one or two lines]
- **Decision:** Accepted / Modified / Rejected
- **Why:** [what made you accept, change or throw it away]
- **What I checked:** [how you verified it: read it field by field, ran tools/check_db.py, ran the tests, restarted the app ...]
- **Decisions the AI made that I did not specify:** [paste the answer to prompt 05, or "none"]
- **Commit:** [the commit message or hash where this landed]

---

### Entry 1: Generate the initial schema

- **Date:** 2026-12-28
- **Tool:** Claude Code (desktop app), Claude Opus 5.6
- **Task (why I used AI here):** I used AI to help me create the initial schema
- **Prompt (verbatim):**

  ```text
  Read docs/data-model.md and AGENTS.md.

  Create ONE file, schema/001_initial.sql, that builds exactly the tables, fields and rules in
  docs/data-model.md, using SQLite syntax.
  - Do not change any other file.
  - Do not add tables or fields I did not list.
  - Use the delete rule I wrote in docs/data-model.md. If it is missing, STOP and ask me.
  - Store dates as TEXT in YYYY-MM-DD form.
  - Put a short comment on each line that has a rule (NOT NULL, UNIQUE, CHECK, REFERENCES).
  - Include the database trigger described under "Rules for unusual cases". Rules marked "App" or "Not enforced" do not belong in this file.

  After the file, explain each constraint in one line of plain English.
  Then list any decision you made that I did not specify.
  ```

- **What it produced:** `schema/001_initial.sql` with 14 tables and one trigger that only allows drafts to be deleted. No other project file was changed. The AI also reported gaps in the rules as written: blank text and words in number fields were accepted, approval history could be edited or deleted, a resource could point to another investment's phase, and a draft could not be deleted if one of its metrics had a measurement.
- **Decision:** Modified
- **Why:** It matched my data model, but testing showed that my rules let bad data in. `NOT NULL` still accepted blank names and emails, and SQLite accepted the word "abc" as a number of FTEs and 2027.5 as a financial year. I had checks added so that required text can't be blank and number fields only hold numbers. Saved approval decisions could also be edited or deleted, even though my data model says they are never changed or removed. Finance, Investment Boards and auditors would want a full history of decision making, so I had two triggers added to block both. A resource could also be linked to another investment's phase, so I had that link tightened.  It also made the euro fields `VIRTUAL` (calculated when read, not stored), which I had not specified; I left that in and noted it.
- **What I checked:** Before accepting the schema, I had it compared with my data model using the checklist in the lab guide, and had the gaps in my rules reviewed. The two files matched, but the tests showed that blank text, words in number fields and edits to approval history were getting through. I had the planned fixes written down in "What I changed after testing" before any were made, and had them retested afterwards. I then ran `python tools/migrate.py app.db`, which applied `001_initial.sql` successfully.
- **Checks the AI reported running:** applied the file to a temporary database with `tools/migrate.py`, compared tables and fields with the data model (14 tables, 114 fields), and tried 42 bad inserts and deletes, which were all rejected.
- **Decisions the AI made that I did not specify:** the trigger's name (`investments_delete_drafts_only`) and message, `VIRTUAL` for the calculated euro fields, no `AUTOINCREMENT` on ids, the comment wording, and putting rules that compare two fields at the bottom of each table.
- **Commit:** Add initial schema from data model

### Entry 2: Write SQL to test the database with bad data

- **Date:** 2026-12-28
- **Tool:** Claude Code (desktop app), Claude Opus 5.6
- **Task (why I used AI here):** writing `INSERT` statements for my own tables, so I could try to put bad data into the database three times. I asked the AI not to run them or tell me the result, so that I could predict and test it myself.
- **Prompt (verbatim):**

  ```text
  You will try to put bad data into your database three times. For each one, write your prediction first: will
  the database accept it or reject it?
  You need some SQL 
  INSERT statements for your own tables. Ask your agent:
  Using schema/001_initial.sql, write SQLite INSERT statements for me: first one good row
  in each parent table, then (A) a row that repeats a UNIQUE value, (B) a row that breaks a
  CHECK rule, (C) a child row whose foreign key points at id 999, which does not exist.
  Do NOT run them and do NOT tell me whether they will succeed.
  ```

- **What it produced:** eight `INSERT` statements as `tools/sql.py` commands: five good rows (`users`, `capacity_pool`, `investments`, `metrics`, `phases`) and three bad ones. No project files were changed.
- **Decision:** Accepted
- **Why:** I ran all eight statements without changing them. The five good rows went in, and each bad row tested the one rule I had asked for.
- **What I checked:** ran each statement against `app.db` with `tools/sql.py`. (A) A second user with the same email was rejected by the `UNIQUE` rule. (B) A job type with minus 5 FTEs was rejected by the `CHECK` rule. (C) A measurement for metric 999, which does not exist, was accepted, because `tools/sql.py` uses a plain connection and SQLite ignores foreign keys unless `PRAGMA foreign_keys = ON` is run. I would have predicted that all three would be rejected, so I was right about A and B but wrong about C. I then ran `tools/check_db.py`, which found the orphan (row 1 in `measurements`), deleted it, and repeated C with `--fk`, which switches foreign keys on. This time it was rejected by the `FOREIGN KEY` rule. A final check found no orphans. This is why rule 3 in `AGENTS.md` says every connection must run `PRAGMA foreign_keys = ON`.
- **Decisions the AI made that I did not specify:** the made-up values, which table each test used, which five tables counted as parents, looking up linked rows by email or name instead of assuming their id is 1, and placeholder text instead of a real password hash.
- **Commit:** none, as no code was changed

### Entry 3: Move the app onto the new database

- **Date:** 2026-12-29
- **Tool:** Claude Code (desktop app), Claude Opus 5.6
- **Task (why I used AI here):** connecting my existing app to the new database, so that every part of it uses one safe connection and my data is still there after a restart.
- **Prompt (verbatim):**

  ```text
  Read AGENTS.md, docs/data-model.md and schema/001_initial.sql. Then look at how my app
  currently stores its data: [NAME THE FILE, e.g. app.py, and how it stores data now, e.g.
  "a Python list called tasks" or "I don't know, please find it and tell me before changing it"].
  Make my app store its data in the SQLite database instead:

  1. Create db.py with a get_connection() function that opens the database file (path from the
  environment variable DATABASE_PATH, default app.db), sets row_factory to sqlite3.Row,
  and runs PRAGMA foreign_keys = ON. Every database access in the app must use this function.
  2. In db.py, write simple functions to create, read, list, update and delete [MY MAIN
  ENTITIES]. Use ? placeholders for every value, e.g.
  conn.execute("SELECT * FROM loan WHERE id = ?", (loan_id,))
  Never build SQL with f-strings, .format(), % or +.
  3. When something is not found, the function returns None and the route returns a 404 page.
  4. When the database rejects data (sqlite3.IntegrityError), show a friendly message on the
  form instead of crashing.
  5. Remove any Python lists or dictionaries that were holding app data.
  6. Do not create or change tables: the schema is managed by tools/migrate.py.
  7. Do not rewrite files or features I did not mention. Do not add new libraries.

  When you are done, list every file you changed and what you changed in each, in plain English.
  Then list any decision you made that I did not specify.
  ```

  I sent it with the two placeholders in square brackets unfilled. The AI told me what it found and gave me a plan first, and I replied:

  ```text
  Go ahead
  ```

  After using the app, I reported a problem:

  ```text
  The only thing is that in the timeline section of adding a new investment - there does not seem to be anywhere to add phase information in the app - adding at least one phase is a rule that must be satisfied to allow for an investment submission
  ```

- **What it produced:** changes to `db.py` (`get_connection()`, functions for investments, old copy of the tables removed), `app.py` (uses those functions, no SQL built from strings, 404s and clearer messages), `seed.py` (only fills an empty database), `README.md` (new setup steps) and `templates/inv_overview.html` (strategy added to the submit checklist). After I reported the problem, it also fixed `templates/inv_timeline.html`.
- **Decision:** Modified
- **Why:** the app was already using SQLite, but with an old database and its own copy of the tables, so the work was to move it onto my new schema. The AI said its checks had passed, but when I used the app there was nowhere to add a phase, and an investment cannot be submitted without one. The page looked for my permission under the wrong name (`p.can_planned` instead of `can_planned`), so the form was hidden from everyone. The fault was there before this change. The AI's tests missed it because they sent the phase details straight to the app without checking that the form was on the page. I had it fixed by correcting 11 wrong names in that one file. It shows the importance of having a human in the loop when relying on AI tests.
- **What I checked:** ran `python tools/migrate.py app.db` and `python seed.py`, then created an investment, Customer Service RPA, with a cost, a metric, benefits and a strategy. That is how I found the Timeline problem. After the fix I added the default phases, changed one and submitted the investment, which moved to stage 1. I restarted the app and my data was still there.
- **Checks the AI reported running:** compared 1,144 page views between the old and new app, took an investment through all five approvals, and tested the error messages and a restart, all on temporary databases. After the fix it checked which users can see the phase forms. No permanent tests were written in `tests/`.
- **Decisions the AI made that I did not specify:** `app.db` is always the one in the project folder unless `DATABASE_PATH` is set, two separate update functions for investments, a `delete_investment()` function that no page uses yet, a placeholder instead of a password for the sample users, sample data no longer loading by itself, the wording of the messages, and changing `inv_overview.html`, which was not in its plan.
- **Commit:** `Store data in app.db through get_connection()` and `Show phase forms on the Timeline tab`

---

## Worked example (from the club equipment loans demo in Session 5)

### Entry 2: Generate the initial schema

- **Date:** 2026-11-11
- **Tool:** Claude Code
- **Task (why I used AI here):** turning my finished `docs/data-model.md` into SQL. I had already decided the tables and the delete rule myself; typing CREATE TABLE statements is the kind of mechanical job AI is good at.
- **Prompt (verbatim):**

  ```text
  Read docs/data-model.md and AGENTS.md. Create ONE file, schema/001_initial.sql, that builds
  exactly the tables, fields and rules in docs/data-model.md, using SQLite syntax. Do not
  change any other file. Do not add tables or fields I did not list. After the file, explain
  each constraint in one line of plain English, then list any decision you made that I did
  not specify.
  ```

- **What it produced:** `schema/001_initial.sql` with three tables (member, equipment, loan).
- **Decision:** Modified
- **Why:** it wrote `ON DELETE CASCADE` on both foreign keys even though my data model says RESTRICT. Cascade would wipe a member's loan history if they left the club, and the committee needs that history for insurance. I changed both to `ON DELETE RESTRICT`. It also added `AUTOINCREMENT`, which SQLite does not need here; I left that in and noted it.
- **What I checked:** read the SQL field by field against my data model (checklist in the lab guide), ran `python tools/migrate.py app.db`, then tried three bad inserts with `tools/sql.py`. The orphan loan got in until I used `--fk`, which led to the PRAGMA rule in AGENTS.md.
- **Decisions the AI made that I did not specify:** CASCADE on both foreign keys (changed), AUTOINCREMENT on ids (kept), `DEFAULT (date('now'))` on borrowed_on (kept).
- **Commit:** `Add initial schema from data model (delete rule: RESTRICT)`

> The tool responses in this worked example are illustrative of what agents commonly do. Your log must describe what YOUR tool actually did.
