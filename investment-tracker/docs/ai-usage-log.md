# AI-usage log: IT Investment Tracker

This log is a graded part of CA2. It feeds the AI Fluency declaration (Delegation, Description, Discernment, Diligence). Add an entry every time AI does something meaningful for your project, including the times it got things wrong. Paste prompts **exactly** as you typed them.

## Tools I used

| Tool | Version or plan | What I used it for |
|---|---|---|
| Claude (claude.ai Project) | Claude Sonnet 5.5, Free plan | Data model interview. Coaching and rubric review for CA1 and CA2. No judgement sections written by AI. |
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

### Entry 0: Interview me about my data model

- **Date:** 2026-12-13
- **Tool:** Claude (claude.ai Project), Claude Sonnet 5.5
- **Task (why I used AI here):** Design the data model before generating the schema: interview me about my data one question at a time, then draft `docs/data-model.md` (tables, relationships, delete rule, Mermaid erDiagram).
- **Prompt (verbatim):**

  ```text
  You are helping me design the data model for my app. I am not a professional developer.
  Read CLAUDE.md first.
  My app: [web application that lets a large Irish public sector organisation track its IT investments from business case through approval, delivery and benefits realisation. The tracker records each investment's Name, Owner, Approval, Cost, Value, Timeline, Capacity, Plan and Realisation.]
  Interview me about my data. Rules:

  * Ask ONE question at a time and wait for my answer.
  * Use plain English, no jargon. If you must use a database word, explain it in brackets.
  * Ask about: what each thing is, which details are required, what must never be duplicated,
  which values are only allowed from a fixed list or within limits, how the things connect,
  and what should happen to connected records when something is deleted.
  * Do NOT write any code, SQL or schema.
  * Do NOT decide anything for me. If I am unsure, give me the options and what each means.
  * Stop after about 10 questions.

  When the interview is finished, draft docs/data-model.md using the template already in that
  file. Fill in the tables, the relationships, the delete rule section (with MY reason in my
  words) and a Mermaid erDiagram. Mark anything you guessed with "(GUESS: please check)".
  Then list any decision you made that I did not specify.
  ```

- **What it produced:** An 11-question interview, one question at a time, with options and what each means. I answered each. It then drafted `data-model.md`: 15 tables (required details, rules, source of each rule), relationships, delete rules quoting my reason, a Mermaid erDiagram, a list of decisions I had not specified, open questions and differences from the app today. My data-model template was not available to it, so the layout was its own. No code, SQL or schema was written.
- **Decision:** Modified. Did not modify the questions themselves, but modified rules etc on the back of the questions
- **Why:** A number of questions facilitated the following changes:
	- **Strategy links:** each investment must now have at least one. 
	- **People:** three role flags with a rule that at least one applies, case-insensitive email uniqueness, and a `password_hash` for login (from `AGENTS.md`).
	- **Approval stage:** the deputy is required and must differ from the approver.
	- **Decisions:** added `submission_number`, and comments are required for Rejected or Returned.
	- **Phases:** the name must come from the fixed list and be unique per investment, with date-order checks on planned, forecast and actual dates.
	- **Staff:** fractional FTEs are allowed, and `available_staff` has its own id.
	- **Reviews:** findings and lessons are now required fields. 
	- **Delete rules:** rewritten in my own words, with a "Because" for each. A measurable benefit is now RESTRICT after approval, not cascade, and the approval-needed note appeared.
- **What I checked:** I read every line of the draft. I went through each guess and confirmed or fixed it. I compared it against what would make most business sense, the spec and `AGENTS.md`. I picked my own delete rules and asked Claude to review them. I answered the questions myself and did not accept defaults.
- **Decisions the AI made that I did not specify** (its answer, so "you" is me):
  1. Kept benefits as three lists (measurable, money and other), as your app does.
  2. Added an "Approval stage" list to hold each approver and deputy.
  3. Treated the person submitting as the owner.
  4. Took "cost estimate" to mean the budget figure.
  5. Made email required, and ignored capital letters when checking for duplicate names and emails.
  6. Carried over details from your app that we didn't discuss, such as measurement values and review timing.
  7. Proposed what happens when you remove smaller records, such as a phase.
  8. Kept the investment's name in the change history, so a deleted draft can still be recognised.
  9. Chose the document layout.
- **Commit:** `Add CA2 data-layer setup` (19 December) and `Add data model (written before generating the schema)` (28 December)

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
  currently stores its data: in app.py, and I currently dont know how it stores it data, please find it and tell me before changing it.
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
- **What I checked:** ran `python tools/migrate.py app.db` and `python seed.py`, then created an investment, Customer Service RPA, with a cost, a metric, benefits and a strategy. That is how I found the Timeline problem. After the fix I added the default phases, changed one and submitted the investment, which moved to stage 1. I restarted the app and my data was still there. I also ran `python tools/check_db.py app.db --src .`, which showed 4 crosses in old files the app no longer used. I had those files removed or moved out of the project, and the check then showed nothing to fix.
- **Checks the AI reported running:** compared 1,144 page views between the old and new app, took an investment through all five approvals, and tested the error messages and a restart, all on temporary databases. After the fix it checked which users can see the phase forms. No permanent tests were written in `tests/`.
- **Decisions the AI made that I did not specify:** `app.db` is always the one in the project folder unless `DATABASE_PATH` is set, two separate update functions for investments, a `delete_investment()` function that no page uses yet, a placeholder instead of a password for the sample users, sample data no longer loading by itself, the wording of the messages, and changing `inv_overview.html`, which was not in its plan.
- **Commit:** `Store data in app.db through get_connection()` and `Show phase forms on the Timeline tab`

### Entry 4: Write permanent tests for the database rules and the Timeline page

- **Date:** 2026-12-29
- **Tool:** Claude Code (desktop app), Claude Opus 5.6
- **Task (why I used AI here):** turning my one-off checks into automated tests that can be run again with one command, including a test for the Timeline problem I found in Entry 3.
- **Prompt (verbatim):**

  ```text
  Read AGENTS.md, docs/data-model.md, schema/ and db.py.

  Write tests in tests/test_constraints.py using Python's built-in unittest (they must also run
  with pytest). Each test must create a fresh temporary database by running the files in
  schema/ in number order, and must never touch app.db.

  Write one test for EACH of these, each one trying to put BAD data in and checking it is REJECTED:
  - a duplicate value in a UNIQUE field
  - a value that breaks a CHECK rule
  - a missing value in a required (NOT NULL) field
  - a row pointing at a metric (a measurement for metric 999) that does not exist (foreign key), using db.get_connection()
  - my delete rule: all three, as recorded in docs/data-model.md: RESTRICT (a metric with measurements cannot be deleted), CASCADE (deleting a draft deletes its costs), SET NULL (deleting a draft empties the link in its audit entries). Also test the trigger that stops a submitted investment being deleted
  Also write:
  - one test that saves a record, closes the connection, opens the file again and finds it
  - one test that asking for an id that does not exist returns None (not an error)

  Then write tests in tests/test_timeline_page.py for the Timeline page. Read app.py and
  templates/inv_timeline.html first. Use Flask's test client and a fresh temporary database,
  never app.db. Open the page and check the HTML it returns:
  - the owner of a draft investment with no phases sees the "Add default phases" form
  - once the draft has phases, the owner sees the "Add a phase" form and the Save buttons
  - a user who is not allowed to edit the investment sees none of these
  Do not only post data to the route: that still works when the form is missing from the page,
  which is how a hidden phase form went unnoticed before.

  Do not change my app, db.py or the schema to make a test pass. If a test fails, tell me why.
  Tell me the exact command to run the tests on Windows.
  Then list any decision you made that I did not specify.
  ```

  The Timeline section was the AI's suggestion after I found the hidden form. I asked it to add the wording to the course prompt before I sent it. The AI also suggested the wording for the metric example and the delete rules.

- **What it produced:** 13 tests in `tests/test_constraints.py` (10) and `tests/test_timeline_page.py` (3), with shared set-up in `tests/helpers.py` and an empty `tests/__init__.py`. The app, `db.py` and the schema were not changed.
- **Decision:** Accepted
- **Why:** the tests cover each item in my prompt. They try bad data and check the reason it is rejected, test all three of my delete rules and the trigger for submitted investments, and open the Timeline page to check that the forms are really there. That last check is the one that was missing when the hidden form was not noticed.
- **What I checked:** ran `python -m unittest -v` myself. All 13 tests passed.
- **Checks the AI reported running:** ran the tests with both `unittest` and `pytest`. It also broke 10 things one at a time in temporary copies, including putting the Timeline bug back, and the tests caught all 10. `python -m pytest` on its own stops with an error on my computer because it also finds the course's example tests, so the command to use is `python -m pytest tests`.
- **Not covered yet:** a test for every constraint (for example blank text, words in number fields and locked approval history), the rules in `logic.py`, form validation, the audit trail, and permissions beyond the Timeline page.
- **Decisions the AI made that I did not specify:** the shared `tests/helpers.py` file, which field each test breaks, the made-up names and values, checking the reason for each rejection, and setting the signed-in user directly instead of using the role switcher.
- **Commit:** `Add constraint and Timeline page tests`

#### Decisions the AI made on 28 and 29 December


| Decision                   | What you chose                                                                          | What else you could have chosen                   | Why you chose it                                                   | Risk if it is wrong                                                                               | Decision (keep, change or reject) | Why                                                                            |
| -------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------ |
| Number checks              | `typeof(...)` checks on number fields. You approved the fix; I chose the method         | SQLite `STRICT` tables, or checks only in the app | Works within your data model                                       | Changing it needs a new migration                                                                 | Keep                              | SQLite accepted "abc" as a number until these checks were added.               |
| Resource and phase link    | One link using both phase and investment, plus an extra `UNIQUE` on `phases`            | A trigger, or a check in the app                  | Uses your CASCADE rule and needs no extra code                     | Harder for a beginner to follow                                                                   | Keep                              | It stops a staff need being linked to another investment's phase.              |
| Triggers                   | Three trigger names and their messages, using `ABORT`                                   | Other wording, or app checks only                 | The database refuses whoever asks                                  | Approval history can't be corrected, even for a genuine mistake                                   | Keep                              | A permanent audit trail matters more than being able to correct a mistake.     |
| Euro fields                | Calculated when read (`VIRTUAL`)                                                        | Saved on disk (`STORED`)                          | Never out of step with the cents                                   | Very low                                                                                          | Keep                              | Only the cents are stored, so the two amounts cannot disagree.                 |
| Main entity                | Functions for `investments` only; you left that placeholder blank                       | Functions for all 14 tables                       | Smallest change                                                    | Other SQL is still in `app.py`, which a marker may question                                       | Change                            | I want tidier code, but login and more tests come first.                       |
| Function names             | `create_`, `get_`, `list_`, `update_`, `delete_investment` and `update_investment_plan` | One update function                               | Matches the two forms                                              | Low                                                                                               | Keep                              | Each name says clearly what it does.                                           |
| Draft delete (check first) | `delete_investment()` leaves permissions and audit to whoever calls it                  | Do both inside, or leave it out                   | You asked for a delete function, and `db.py` doesn't know the user | A draft could vanish with no record of who deleted it                                             | Change                            | My rule in `AGENTS.md` says we need to know who deleted a draft.               |
| Saving                     | Functions don't commit; the app does at the end of each request                         | Commit in each function                           | A change and its audit entry save together                         | A script that forgets to commit loses its changes                                                 | Keep                              | A change and its audit entry are saved together or not at all.                 |
| Database location          | `app.db` in the project folder, whichever folder you start from                         | The current folder                                | Avoids creating a second database by accident                      | `migrate.py app.db` uses the current folder, so the two could differ                              | Keep                              | The README runs both from the same folder, so a mix-up is unlikely.            |
| Setup message              | A plain 503 page that always says `app.db`                                              | Show the real path                                | Clear for a beginner                                               | Wrong instruction if `DATABASE_PATH` is set, as it may be in Docker                               | Change                            | It gives the wrong instruction if the app uses another database file.          |
| Friendly errors            | Wording for repeated names, phases and measurement dates                                | One general message                               | Tells people what to fix                                           | The name message could mislead if another rule failed                                             | Change                            | Users should not lose what they typed when an entry is rejected.               |
| Missing items              | 404 when removing something that isn't there                                            | Ignore it, as before                              | Your 404 rule                                                      | Clicking Remove twice shows a 404                                                                 | Keep                              | My rules require a 404 for anything that does not exist.                       |
| Metrics with readings      | The app refuses to remove them                                                          | Delete the readings too, as before                | Your RESTRICT rule                                                 | A metric added by mistake can't be removed once it has a reading                                  | Change                            | Readings now wait for approval, so they cannot stop an owner deleting a draft. |
| Strategy tag               | Required to submit, shown in the checklist                                              | Database check only                               | Matches your rules                                                 | Low                                                                                               | Keep                              | My rules require a strategy tag before submission.                             |
| Audit search               | One fixed query instead of SQL built in pieces                                          | Several separate queries                          | Your "no built SQL" rule                                           | Harder to read, and slower on a very large log                                                    | Keep                              | It follows my rule against building SQL from strings.                          |
| Passwords                  | `no-password-set` for all 11 users                                                      | Real hashes from an environment variable          | There is no login yet                                              | No one can log in until these are replaced, and `seed.py` won't refill a database with data in it | Keep until login is built         | Nobody can log in with the placeholder, and real hashes will come with login.  |
| Emails                     | `first.last@example.ie`                                                                 | `example.com`                                     | Looked suitable for fictional Irish users                          | `example.ie` may be a real domain; `example.com` is reserved for examples                         | Reject                            | `example.com` is reserved for examples, so it cannot belong to anyone real.    |
| Sample data                | No longer loads by itself, and never deletes                                            | Keep loading on first start                       | Protects your data                                                 | A marker who skips the README sees only the setup message                                         | Keep                              | It stops saved data being overwritten by accident.                             |
| Removed code               | The old table definitions in `db.py`, plus `connect` and `init_schema`                  | Keep them unused                                  | One source for the tables                                          | Low; Git has them                                                                                 | Keep                              | Two copies of the table definitions could drift apart.                         |
| Old files                  | Backup moved to `lowcode-project-backups`; script removed. You approved both            | Leave them                                        | Cleared the crosses                                                | The backup isn't on GitHub                                                                        | Keep                              | The backup is still on my computer and the script is still in Git.             |
| Test layout                | Shared `helpers.py`, plus an empty `__init__.py`                                        | Repeat the set-up in each file                    | Less repetition                                                    | Plain `pytest` fails on your computer; use `pytest tests`                                         | Keep                              | Every test starts with the same fresh database.                                |
| What is tested             | One example of each type of rule                                                        | Every constraint                                  | It's what the prompt asked for                                     | Untested rules could break unnoticed                                                              | Change                            | `AGENTS.md` asks for a test for every constraint, not one of each type.        |
| Signed-in user             | Set directly in the page tests                                                          | Use the role switcher                             | Less to change when login arrives                                  | Doesn't test signing in                                                                           | Keep                              | These tests check who sees a form, not how people sign in.                     |

### Entry 5: Follow-up fixes from the decisions table

- **Date:** 2026-12-29
- **Tool:** Claude Code (desktop app), Claude Opus 5.6
- **Task (why I used AI here):** making the small changes that came out of my decisions table: when metric readings can be recorded, who deleted a draft, the setup message and the sample emails.
- **Prompt (verbatim):**

  ```text
  Ok - for draft delete I want to floow the agents.md rule - so my reason should follow that here. for metrics with reading - please suggest what I should do. For main entity - your suggestion makes sense - pleae draft an answer for same. for the reasons that are too thin - please draft improved explanations. For the answers for "facts supporting keeping it" please populate them into "why" in the table.
  ```

  The AI suggested only allowing readings once an investment is approved, and asked if it should block them until then. I replied:

  ```text
  Yes, block them
  ```

  It then recommended making the three other small fixes before my pull request. I replied:

  ```text
  Yes, make them
  ```

- **What it produced:**
  - Readings: `app.py` and `templates/inv_realisation.html` only allow them once an investment is approved. The specification and `docs/data-model.md` now say the same.
  - Draft delete: `db.py` records who deleted a draft, and `templates/_audit_table.html` shows its name.
  - Setup message: `app.py` and `seed.py` show the real database path.
  - Emails: `seed.py` and an example in `docs/data-model.md` use `example.com`.
  - Tests: new `tests/test_measurements.py` and `tests/test_setup_and_audit_page.py`, with changes to the existing tests to match.
- **Decision:** Accepted
- **Why:** I wanted an owner to be able to delete a draft even if a metric had a reading. The AI found that a reading on a draft made the database refuse the delete. Blocking readings until approval fixes this and keeps my RESTRICT rule. Recording who deleted a draft follows my own rule in `AGENTS.md`, which the AI's first version did not meet.
- **What I checked:** in the browser, the option to record a metric reading was not there for an investment that is not approved, and was there for one that is. I ran `python -m unittest -v` and all 23 tests passed. I updated the emails in my own database with `python tools/sql.py`, which changed 11 rows.
- **Checks the AI reported running:** ran the new tests before each change to see them fail, then all 23 with both `unittest` and `pytest`. It followed the new setup message on a temporary database and tried the email update on a copy first.
- **Not checked on screen:** deleting a draft, because the app has no delete button yet. Only the automated tests cover it.
- **Decisions the AI made that I did not specify:** blocking readings at every status except Approved, the wording of the messages, writing the delete entry in `db.py` instead of using `audit()`, adding the draft's name to its older audit entries before it is deleted, and showing the full folder path on the setup page.
- **Commit:** `Only record measurements once approved`, `Record who deleted a draft` and `Show real database path and use example.com emails`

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
