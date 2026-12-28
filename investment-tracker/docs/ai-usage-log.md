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
