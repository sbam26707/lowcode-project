# Data model: IT Investment Tracker

> Table and field names match the app's existing code (`db.py`), so the working app does not need to be rewritten.
> Fields marked **New** are not in the app yet. Rules follow `AGENTS.md`.

## The app in one sentence

Staff in a large Irish public sector organisation use it to track IT investments from business case through sequential approval, delivery and benefits realisation.

## Entities (the things the app stores)

| Entity | One row means... |
|---|---|
| `users` | One fictional user, with their group and any approval stage they approve or deputise for |
| `investments` | One IT investment tracked from draft through approval, delivery and closure, including its strategy tags and delivery plan |
| `approvals` | The current state of one approval stage for one investment (five rows per investment) |
| `approval_history` | One approval decision that has been made. Never changed or removed |
| `costs` | One year's budget, forecast and actual cost figures for an investment |
| `metrics` | One quantified metric used to track an investment's expected benefit |
| `measurements` | One dated reading recorded against a metric |
| `fin_benefits` | One financial benefit (cost saving, cost avoidance or new revenue) for an investment |
| `nonfin_benefits` | One non-financial benefit for an investment |
| `phases` | One delivery phase for an investment (Initiation through Close) |
| `resources` | One staff requirement for a specific delivery phase |
| `capacity_pool` | One job type's total available capacity (FTE) |
| `reviews` | One post-go-live review (at 6 or 12 months) for an investment |
| `audit` | One audit-log entry recording who changed what and when |

## Fields

*Note: all `id` fields are assigned by SQLite. Dates are `TEXT` as `YYYY-MM-DD`. Money is stored as whole cents in `_cents` fields; the matching euro fields are calculated.*

### `users`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `name` | TEXT | yes | NOT NULL, CHECK (length(trim(name)) > 0), CHECK (length(name) <= 120) | Aoife Brennan |
| `title` | TEXT | yes | NOT NULL, CHECK (length(trim(title)) > 0), CHECK (length(title) <= 120) | Investment Owner |
| `email` | TEXT | yes | **New.** NOT NULL, UNIQUE COLLATE NOCASE, CHECK (length(trim(email)) > 0), CHECK (length(email) <= 120). Used to log in | aoife.brennan@example.com |
| `password_hash` | TEXT | yes | **New.** NOT NULL, CHECK (length(trim(password_hash)) > 0), CHECK (length(password_hash) <= 255). Werkzeug hash only, never plain text | scrypt:32768:8:1$... |
| `grp` | TEXT | yes | NOT NULL, CHECK (grp IN ('owner', 'pmo', 'finance', 'leadership')) | owner |
| `approver_stage` | INTEGER | no | UNIQUE, CHECK (approver_stage IS NULL OR (typeof(approver_stage) = 'integer' AND approver_stage BETWEEN 1 AND 5)) | 1 |
| `deputy_stage` | INTEGER | no | **New.** UNIQUE, CHECK (deputy_stage IS NULL OR (typeof(deputy_stage) = 'integer' AND deputy_stage BETWEEN 1 AND 5)); table-level CHECK (approver_stage IS NULL OR deputy_stage IS NULL OR deputy_stage <> approver_stage) | 2 |
| `is_active` | INTEGER | yes | **New.** NOT NULL DEFAULT 1, CHECK (is_active IN (0, 1)) | 1 |

### `investments`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `name` | TEXT | yes | NOT NULL, UNIQUE COLLATE NOCASE, CHECK (length(trim(name)) > 0), CHECK (length(name) <= 120) | Payroll Modernisation |
| `owner_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `users(id)` | 1 |
| `description` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(description) <= 2000) | Replace legacy payroll system. |
| `status` | TEXT | yes | NOT NULL DEFAULT 'Draft', CHECK (status IN ('Draft', 'In approval', 'Approved', 'Rejected', 'Returned for rework', 'Cancelled')) | Draft |
| `current_stage` | INTEGER | no | CHECK (current_stage IS NULL OR (typeof(current_stage) = 'integer' AND current_stage BETWEEN 1 AND 5)). Empty for a draft and after final approval | 3 |
| `stage_entered` | TEXT | no | CHECK (stage_entered IS NULL OR stage_entered IS date(stage_entered)). Used to show days waiting | 2026-12-19 |
| `created_at` | TEXT | yes | NOT NULL, CHECK (created_at IS date(created_at)) | 2026-12-01 |
| `updated_at` | TEXT | yes | NOT NULL, CHECK (updated_at IS date(updated_at)) | 2026-12-19 |
| `strategic_statement` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(strategic_statement) <= 2000) | Aligns with Digital Gov Strategy. |
| `strategic_tags` | TEXT | conditional | NOT NULL DEFAULT '', CHECK (length(strategic_tags) <= 500), CHECK (status = 'Draft' OR length(trim(strategic_tags)) > 0). A draft can be saved without one | Climate Action Plan |
| `approach` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(approach) <= 2000) | Phased rollout |
| `scope` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(scope) <= 2000) | Core payroll and HR sync |
| `deliverables` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(deliverables) <= 2000) | New payroll module |
| `assumptions` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(assumptions) <= 2000) | Vendor API ready in Q1 |
| `dependencies` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(dependencies) <= 2000) | Finance ledger upgrade |
| `risks` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(risks) <= 2000) | Data migration delay |

`strategic_tags` holds one or more strategies separated by `|`. The app offers a fixed list and an "other" box.

### `approvals`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `stage` | INTEGER | yes | NOT NULL, CHECK (typeof(stage) = 'integer' AND stage BETWEEN 1 AND 5); UNIQUE (investment_id, stage) | 1 |
| `stage_name` | TEXT | yes | NOT NULL, CHECK (stage_name IN ('Business Case', 'Portfolio Manager review', 'Finance Sign-off', 'Technical / Architecture Review', 'Investment Board')) | Business Case |
| `approver_id` | INTEGER | no | FOREIGN KEY to `users(id)` | 4 |
| `status` | TEXT | yes | NOT NULL DEFAULT 'Not yet reached', CHECK (status IN ('Not yet reached', 'Pending', 'Approved', 'Rejected', 'Returned for rework')) | Pending |
| `decision_date` | TEXT | no | CHECK (decision_date IS NULL OR decision_date IS date(decision_date)) | 2026-12-19 |
| `comments` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(comments) <= 2000) | Needs clearer risk plan. |
| `conditions` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(conditions) <= 2000) | Review Q2 spend |

### `approval_history`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `stage` | INTEGER | yes | NOT NULL, CHECK (typeof(stage) = 'integer' AND stage BETWEEN 1 AND 5) | 1 |
| `stage_name` | TEXT | yes | NOT NULL, CHECK: same list as `approvals.stage_name` | Business Case |
| `approver_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `users(id)` (cannot be the submitter: checked by the app) | 4 |
| `approver_name` | TEXT | yes | NOT NULL, CHECK (length(trim(approver_name)) > 0), CHECK (length(approver_name) <= 120) | Seán Murphy |
| `decision` | TEXT | yes | NOT NULL, CHECK (decision IN ('Approved', 'Rejected', 'Returned for rework')) | Approved |
| `decision_date` | TEXT | yes | NOT NULL, CHECK (decision_date IS date(decision_date)) | 2026-12-19 |
| `comments` | TEXT | conditional | NOT NULL DEFAULT '', CHECK (length(comments) <= 2000), CHECK (decision = 'Approved' OR length(trim(comments)) > 0) | Needs clearer risk plan. |
| `conditions` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(conditions) <= 2000) | Review Q2 spend |

### `costs`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `fy` | INTEGER | yes | NOT NULL, CHECK (typeof(fy) = 'integer' AND fy BETWEEN 2000 AND 2100); UNIQUE (investment_id, fy) | 2027 |
| `budget_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (typeof(budget_cents) = 'integer' AND budget_cents >= 0) | 25000000 |
| `budget` | REAL | calculated | GENERATED from `budget_cents` / 100.0. Read-only, for display | 250000.0 |
| `actual_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (typeof(actual_cents) = 'integer' AND actual_cents >= 0) | 0 |
| `actual` | REAL | calculated | GENERATED from `actual_cents` / 100.0. Read-only, for display | 0.0 |
| `forecast_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (typeof(forecast_cents) = 'integer' AND forecast_cents >= 0) | 24000000 |
| `forecast` | REAL | calculated | GENERATED from `forecast_cents` / 100.0. Read-only, for display | 240000.0 |

### `metrics`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `name` | TEXT | yes | NOT NULL, CHECK (length(trim(name)) > 0), CHECK (length(name) <= 120) | Processing time |
| `unit` | TEXT | yes | NOT NULL, CHECK (length(trim(unit)) > 0), CHECK (length(unit) <= 50) | hours |
| `direction` | TEXT | yes | NOT NULL, CHECK (direction IN ('higher', 'lower')) | lower |
| `baseline` | REAL | yes | NOT NULL, CHECK (typeof(baseline) = 'real') | 12.0 |
| `target` | REAL | yes | NOT NULL, CHECK (typeof(target) = 'real') | 4.0 |
| `target_date` | TEXT | yes | NOT NULL, CHECK (target_date IS date(target_date)) | 2028-06-30 |
| `owner_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `users(id)`. The benefit owner | 1 |

### `measurements`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `metric_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `metrics(id)` | 1 |
| `date` | TEXT | yes | NOT NULL, CHECK (date IS date(date)); UNIQUE (metric_id, date) | 2027-03-31 |
| `value` | REAL | yes | NOT NULL, CHECK (typeof(value) = 'real') | 8.5 |

### `fin_benefits`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `type` | TEXT | yes | NOT NULL, CHECK (type IN ('Cost saving', 'Cost avoidance', 'New revenue')) | Cost saving |
| `description` | TEXT | yes | NOT NULL, CHECK (length(trim(description)) > 0), CHECK (length(description) <= 2000) | Lower licence fees |
| `amount_cents` | INTEGER | yes | NOT NULL, CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0) | 5000000 |
| `amount` | REAL | calculated | GENERATED from `amount_cents` / 100.0. Read-only, for display | 50000.0 |
| `realised_amount_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (typeof(realised_amount_cents) = 'integer' AND realised_amount_cents >= 0) | 0 |
| `realised_amount` | REAL | calculated | GENERATED from `realised_amount_cents` / 100.0. Read-only, for display | 0.0 |

### `nonfin_benefits`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `category` | TEXT | yes | NOT NULL, CHECK (category IN ('Service improvement', 'Citizen or staff experience', 'Compliance', 'Risk reduction')) | Compliance |
| `description` | TEXT | yes | NOT NULL, CHECK (length(trim(description)) > 0), CHECK (length(description) <= 2000) | Meets audit standard |

### `phases`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY; UNIQUE (id, investment_id), needed by the link from `resources` | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `position` | INTEGER | yes | NOT NULL, CHECK (typeof(position) = 'integer') | 1 |
| `name` | TEXT | yes | NOT NULL, CHECK (name IN ('Initiation', 'Design', 'Build', 'Test', 'Deploy', 'Close')); UNIQUE (investment_id, name) | Initiation |
| `planned_start` | TEXT | yes | NOT NULL, CHECK (planned_start IS date(planned_start)) | 2027-01-01 |
| `planned_end` | TEXT | yes | NOT NULL, CHECK (planned_end IS date(planned_end)), CHECK (planned_end >= planned_start) | 2027-03-31 |
| `forecast_start` | TEXT | no | CHECK (forecast_start IS NULL OR forecast_start IS date(forecast_start)) | 2027-01-01 |
| `forecast_end` | TEXT | no | CHECK (forecast_end IS NULL OR forecast_end IS date(forecast_end)), CHECK (forecast_end >= forecast_start) | 2027-04-05 |
| `actual_start` | TEXT | no | CHECK (actual_start IS NULL OR actual_start IS date(actual_start)) | 2027-01-04 |
| `actual_end` | TEXT | no | CHECK (actual_end IS NULL OR actual_end IS date(actual_end)), CHECK (actual_end >= actual_start) | 2027-04-02 |
| `status` | TEXT | yes | NOT NULL DEFAULT 'Not started', CHECK (status IN ('Not started', 'In progress', 'Complete')) | Not started |

### `resources`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `phase_id` | INTEGER | yes | NOT NULL, FOREIGN KEY (phase_id, investment_id) to `phases(id, investment_id)`, so the phase must belong to the same investment | 1 |
| `role` | TEXT | yes | NOT NULL, FOREIGN KEY to `capacity_pool(role)` | Developer |
| `ftes` | REAL | yes | NOT NULL, CHECK (typeof(ftes) = 'real' AND ftes > 0). Fractions allowed | 1.5 |

### `capacity_pool`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `role` | TEXT | yes | NOT NULL, PRIMARY KEY, CHECK (role IN ('Developer', 'Business Analyst', 'Project Manager', 'Architect', 'Tester', 'Change Manager')) | Developer |
| `ftes` | REAL | yes | NOT NULL, CHECK (typeof(ftes) = 'real' AND ftes >= 0) | 26.0 |

### `reviews`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investments(id)` | 1 |
| `months_after` | INTEGER | yes | NOT NULL, CHECK (months_after IN (6, 12)); UNIQUE (investment_id, months_after) | 6 |
| `review_date` | TEXT | no | CHECK (review_date IS NULL OR review_date IS date(review_date)). Required by the app once the review is done | 2028-01-15 |
| `reviewer_id` | INTEGER | conditional | FOREIGN KEY to `users(id)`. Required by the app once the review is done | 4 |
| `findings` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(findings) <= 2000) | On target for savings. |
| `lessons` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(lessons) <= 2000) | Start testing earlier. |

### `audit`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `ts` | TEXT | yes | NOT NULL, CHECK (ts IS datetime(ts)) | 2026-12-19 15:30:00 |
| `user_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `users(id)` | 1 |
| `user_name` | TEXT | yes | NOT NULL, CHECK (length(trim(user_name)) > 0), CHECK (length(user_name) <= 120) | Aoife Brennan |
| `investment_id` | INTEGER | no | FOREIGN KEY to `investments(id)`. Empty for changes not about an investment, or once a draft is deleted | 1 |
| `investment_name` | TEXT | no | **New.** CHECK (length(investment_name) <= 120). Kept so deleted drafts remain recognisable | Payroll Modernisation |
| `area` | TEXT | yes | NOT NULL, CHECK (length(trim(area)) > 0), CHECK (length(area) <= 500) | Investment |
| `field` | TEXT | yes | NOT NULL, CHECK (length(trim(field)) > 0), CHECK (length(field) <= 120) | status |
| `old_value` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(old_value) <= 5000) | Draft |
| `new_value` | TEXT | no | NOT NULL DEFAULT '', CHECK (length(new_value) <= 5000) | In approval |

## Relationships

- One `users` row owns many `investments`. Each investment has exactly one owner.
- One investment has exactly five `approvals` rows, and none or many `approval_history` rows.
- To be submitted, an investment needs at least one `costs` row, one `metrics` row and one `phases` row (checked by the app), and at least one strategy tag (checked by the app and the database).
- One investment has none or many `fin_benefits`, `nonfin_benefits` and `reviews`.
- One `metrics` row has none or many `measurements`.
- One `phases` row has none or many `resources`.
- One `capacity_pool` role links to many `resources`.
- One user can own metrics, make approval decisions, carry out reviews and appear in many `audit` rows.

## Who can do what

The server checks these rules on every request. A user has one group, and may also be an approver or deputy.

| User | Can do |
|---|---|
| Owner (`grp` = owner) | Create investments, and edit their own while they are Draft or Returned for rework. After approval, update forecast and actual phase dates, measurements, achieved amounts and reviews on their own investments |
| Portfolio team (`grp` = pmo) | View everything, edit `capacity_pool`, and update phase dates, achieved amounts and reviews on any investment. Record measurements on any approved investment |
| Finance (`grp` = finance) | Edit actual and forecast costs and achieved benefit amounts on any investment |
| Leadership (`grp` = leadership) | View only |
| Approver (`approver_stage`) or deputy (`deputy_stage`) | Also record a decision, only at the current stage and only where they are its approver or deputy |

## Rules for unusual cases

| Case | Rule | Where it is enforced |
|---|---|---|
| The approver submitted the investment | The deputy decides. They are always different people, so one of them can always decide. | App |
| Both the approver and the deputy are unavailable | The investment waits at that stage. There is no screen to change approvers (known limitation). | Not enforced |
| Cancelling an investment | Only its owner or the portfolio team can cancel, and only while it is In approval, Returned for rework or Approved. A reason is required and is saved in `audit.new_value`. | App |
| An approver or deputy becomes inactive | They must be replaced before being marked inactive. There is no user management screen, so this is done outside the app (known limitation). | Not enforced |
| Deleting an investment that has been submitted | Refused. A trigger blocks deleting any `investments` row whose status is not Draft. | Database trigger |
| Changing or removing an approval decision | Refused. Two triggers block any edit or delete of an `approval_history` row. | Database trigger |

## The delete rule (my decision, with my reason)

### `investments` (drafts vs. submitted)

| Link                                                                                         | Rule I chose                  | Why (my reason)                                                                                                                                                                                                                        |
| -------------------------------------------------------------------------------------------- | ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `investments` → `costs`, `metrics`, `fin_benefits`, `nonfin_benefits`, `phases`, `resources` | **CASCADE - for drafts only** | If an investment is only ever at draft stage, the business will not be overly concerned with keeping records, but would want to understand who deleted it for audit purposes - but the underlying information is not overly important. |
| `investments` → `approvals`                                                                  | **CASCADE - for drafts only** | These five rows are created automatically with every draft and hold no decisions until it is submitted, so nothing needed for audit is lost. Real decisions are kept in `approval_history`.                                            |
| `investments` → `approval_history`                                                           | **RESTRICT**                  | If an investment got to the first submission stage or beyond - Finance, Investment Boards and auditors would want a full history of decision making.                                                                                   |
| `investments` → `reviews`                                                                    | **RESTRICT**                  | Reviews only exist after approval and hold findings and lessons learned. It is important for audit purposes to ensure that a record of these reviews are maintained.                                                                   |
| `investments` → `audit`                                                                      | **SET NULL**                  | Every draft has a "created" entry. The history must survive the delete for audit and data retention purposes                                                                                                                           |

### `users`

| Link | Rule I chose | Why (my reason) |
| --- | --- | --- |
| Every link to a user | **RESTRICT** | It is important to understand what records are linked to a person - and in this instance that includes `investments.owner_id`, `approvals`, `approval_history.approver_id`, `metrics.owner_id`, `reviews.reviewer_id`, `audit.user_id`.  I don't want any of these records to be impacted if a person was to be deleted.<br>2. For ease of transferring the ownership of these records to a new owner in the event the original owner leaves the organisation or role - marking the original owner as inactive enables an easy search for all records that person previously owned and facilitating an efficient change of ownership records transfer.<br>3. For audit and finance purposes we would want to understand who originally owned or approved investment spend |

### Smaller records

| Link                          | Rule I chose | Why (my reason)                                                                                                                                                                                                                                                                                                             |
| ----------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `phases` → `resources`        | **CASCADE**  | A staff need does not have any meaning on its own if its parent phase no longer exists                                                                                                                                                                                                                                      |
| `metrics` → `measurements`    | **RESTRICT** | Deletion of a measurable benefit that was forecast at investment approval stage would allow for removal of a potential key factor as to why the investment was approved. If post delivery the measurable benefit is not performing well - from a governance and audit perspective it is key that is not able to be deleted. |
| `capacity_pool` → `resources` | **RESTRICT** | A stage links to decisions, and a job type to staff needs. Staff needs use the job type to count capacity so this requires restriction                                                                                                                                                                                      |

## Diagram

```mermaid
erDiagram
    users ||--o{ investments : owns
    users |o--o{ approvals : "is approver for"
    users ||--o{ approval_history : decides
    users ||--o{ metrics : "is responsible for"
    users |o--o{ reviews : "carries out"
    users ||--o{ audit : makes
    investments ||--|{ approvals : "has five"
    investments ||--o{ approval_history : gets
    investments ||--o{ costs : has
    investments ||--o{ metrics : expects
    investments ||--o{ fin_benefits : expects
    investments ||--o{ nonfin_benefits : expects
    investments ||--o{ phases : has
    investments ||--o{ resources : needs
    investments ||--o{ reviews : has
    investments |o--o{ audit : "is recorded in"
    metrics ||--o{ measurements : has
    phases ||--o{ resources : has
    capacity_pool ||--o{ resources : "role of"
```

## What I changed after testing

Fill this in as you go. It is great material for the "design decisions" section of your CA2 write-up.

| Date       | What I changed                                                                                                                                                                                                                                                                                        | Why (what testing showed me)                                                                                                                                    |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 28/12/2026 | Required free-text fields must now contain more than spaces: `users` (`name`, `title`, `email`, `password_hash`), `investments.name`, `approval_history.approver_name`, `metrics` (`name`, `unit`), `description` in `fin_benefits` and `nonfin_benefits`, and `audit` (`user_name`, `area`, `field`) | `NOT NULL` only stops a missing value. A blank investment name, a name made only of spaces, a blank email and a blank metric unit were all accepted             |
| 28/12/2026 | Decimal fields must now hold a number: `metrics.baseline`, `metrics.target`, `measurements.value`, `resources.ftes`, `capacity_pool.ftes`                                                                                                                                                             | SQLite does not enforce the field type by itself. The word "abc" was accepted in all five fields                                                                |
| 28/12/2026 | Whole-number fields must now hold a whole number: `phases.position`, `costs.fy`, `approvals.stage`, `approval_history.stage`, `investments.current_stage`, `users.approver_stage`, `users.deputy_stage`                                                                                               | The word "abc" was accepted as a phase position, 2027.5 as a financial year, 1.5 as an approval history stage, and 2.5 as a current stage and an approver stage |
| 28/12/2026 | Added two triggers on `approval_history` that refuse any edit or delete                                                                                                                                                                                                                               | This file says a decision is "never changed or removed", but a saved decision could be edited and deleted                                                       |
| 28/12/2026 | `resources` now links to `phases` by phase and investment together, keeping the CASCADE rule. This needed `UNIQUE (id, investment_id)` on `phases`                                                                                                                                                    | A staff need for one investment was accepted against a phase belonging to a different investment                                                                |
| 28/12/2026 | No change to the schema. Confirmed that every connection must run `PRAGMA foreign_keys = ON` (rule 3 in `AGENTS.md`)                                                                                                                                                                                  | A measurement for metric 999, which does not exist, was accepted on a plain connection and became an orphan. With foreign keys on, the same row was rejected    |
| 29/12/2026 | No change to the schema. The app only accepts `measurements` once the investment is Approved. The RESTRICT rule on `metrics` is unchanged                                                                                                                                                             | The portfolio team could add a reading to a draft, and the database then refused to delete that draft                                                           |
| 29/12/2026 | No change to the schema. Deleting a draft now writes a "deleted" entry to `audit` and fills in `audit.investment_name`                                                                                                                                                                                | A deleted draft left no record of who deleted it, and `investment_name` was empty                                                                               |
| 29/12/2026 | No change to the schema. The setup message now shows the real path of the database file                                                                                                                                                                                                               | The message always said `app.db`, even when `DATABASE_PATH` pointed to another file                                                                             |
| 29/12/2026 | No change to the schema. Sample emails in `users.email` now use `example.com` instead of `example.ie`                                                                                                                                                                                                 | Found when reviewing the AI's decisions, not by testing: `example.com` is reserved for examples, but `example.ie` may be a real domain                          |
| 29/12/2026 | **Planned, not done yet:** test every constraint                                                                                                                                                                                                                                                      | The tests cover one example of each type of rule, but the schema has 96 `CHECK` rules                                                                           |
| 29/12/2026 | **Planned, not done yet:** keep what the user typed when the database rejects an entry                                                                                                                                                                                                                | On most forms the user is sent back to the page and loses what they typed                                                                                       |
| 29/12/2026 | **Planned, not done yet:** move the remaining database code from `app.py` to `db.py`, after login and more tests                                                                                                                                                                                      | Found when reviewing the AI's decisions, not by testing: only `investments` has functions in `db.py`                                                            |


## Decisions I made that you did not specify

- Kept the app's `grp` field for roles, because its four groups already cover owners, the portfolio team, finance and view-only users.
- Recorded deputies as a `deputy_stage` field on `users`, to match the existing `approver_stage` field, so there is no separate table of approval stages.
- Kept strategy tags as one text field on `investments`, as the app does now. At least one is required to submit an investment, but not to save a draft.
- Kept the app's two approval tables: `approvals` for the current state and `approval_history` for the permanent record.
- Used the email address as the login name.
- Used a database trigger to stop submitted investments being deleted, because `ON DELETE CASCADE` cannot apply to drafts only.
- Limited cancelling to investments that are In approval, Returned for rework or Approved.
