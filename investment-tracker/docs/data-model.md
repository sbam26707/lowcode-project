# Data model: IT Investment Tracker

> This data model follows `data-model template.md` and aligns every field, type and constraint with `CLAUDE.md`.
> All previous `*(GUESS)*` items have been confirmed and resolved.

## The app in one sentence

Staff in a large Irish public sector organisation use it to track IT investments from business case through sequential approval, delivery and benefits realisation.

## Entities (the things the app stores)

| Entity | One row means... |
|---|---|
| `person` | One fictional user who can submit, approve or oversee investments |
| `approval_stage` | One step in the fixed five-stage approval sequence, with its named approver and deputy |
| `investment` | One IT investment tracked from draft through approval, delivery and closure |
| `strategy_link` | One link between an investment and a public sector strategy |
| `approval_decision` | One approver's decision for an investment at a given stage and submission number |
| `cost` | One year's budget, forecast and actual cost figures for an investment |
| `measurable_benefit` | One quantified metric used to track an investment's expected benefit |
| `money_benefit` | One financial benefit (cost saving, cost avoidance or new revenue) for an investment |
| `other_benefit` | One non-financial benefit for an investment |
| `benefit_measurement` | One dated reading recorded against a measurable benefit |
| `phase` | One delivery phase for an investment (Initiation through Close) |
| `staff_need` | One staff requirement for a specific delivery phase |
| `available_staff` | One job type's total available capacity (FTE) |
| `review` | One post-go-live review (at 6 or 12 months) for an investment |
| `change_history` | One audit-log entry recording who changed what and when |

## Fields

*Note: Per `CLAUDE.md`, all `id` columns are `INTEGER PRIMARY KEY` assigned by SQLite, all `TEXT` columns have a `CHECK` on maximum length (120 for names, 2000 for long text), all dates are `TEXT` as `YYYY-MM-DD` with `CHECK (col IS date(col))`, all money is stored as `INTEGER` cents in `_cents` columns, and all true/false flags are `INTEGER NOT NULL CHECK (col IN (0, 1))`.*

### `person`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `name` | TEXT | yes | NOT NULL, CHECK (length(name) <= 120) | Aoife Murphy |
| `email` | TEXT | yes | NOT NULL, UNIQUE COLLATE NOCASE, CHECK (length(email) <= 120) | aoife.murphy@example.ie |
| `password_hash` | TEXT | yes | NOT NULL, CHECK (length(password_hash) <= 255) — Werkzeug hash only, never plain text | pbkdf2:sha256:... |
| `is_submitter` | INTEGER | yes | NOT NULL, CHECK (is_submitter IN (0, 1)) | 1 |
| `is_approver` | INTEGER | yes | NOT NULL, CHECK (is_approver IN (0, 1)) | 0 |
| `is_overseer` | INTEGER | yes | NOT NULL, CHECK (is_overseer IN (0, 1)) — table-level CHECK (is_submitter + is_approver + is_overseer >= 1) | 0 |
| `is_active` | INTEGER | yes | NOT NULL, CHECK (is_active IN (0, 1)) | 1 |

### `approval_stage`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `stage_order` | INTEGER | yes | NOT NULL, UNIQUE, CHECK (stage_order BETWEEN 1 AND 5) | 1 |
| `name` | TEXT | yes | NOT NULL, UNIQUE, CHECK (name IN ('Head of Department', 'Portfolio Manager', 'Finance Director', 'CIO', 'Investment Board')) | Head of Department |
| `approver_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `person(id)` (must be an active person) | 2 |
| `deputy_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `person(id)`, CHECK (deputy_id != approver_id) (must be a different person) | 3 |

### `investment`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `name` | TEXT | yes | NOT NULL, UNIQUE COLLATE NOCASE, CHECK (length(name) <= 120) | Payroll Modernisation |
| `owner_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `person(id)` | 1 |
| `short_description` | TEXT | yes | NOT NULL, CHECK (length(short_description) <= 2000) | Replace legacy payroll system. |
| `status` | TEXT | yes | NOT NULL, CHECK (status IN ('Draft', 'In approval', 'Approved', 'Rejected', 'Returned for rework', 'Cancelled')) | Draft |
| `strategy_statement` | TEXT | no | CHECK (length(strategy_statement) <= 2000) | Aligns with Digital Gov Strategy. |
| `delivery_approach` | TEXT | no | CHECK (length(delivery_approach) <= 2000) | Phased rollout |
| `delivery_scope` | TEXT | no | CHECK (length(delivery_scope) <= 2000) | Core payroll and HR sync |
| `delivery_deliverables` | TEXT | no | CHECK (length(delivery_deliverables) <= 2000) | New payroll module |
| `delivery_assumptions` | TEXT | no | CHECK (length(delivery_assumptions) <= 2000) | Vendor API ready in Q1 |
| `delivery_dependencies` | TEXT | no | CHECK (length(delivery_dependencies) <= 2000) | Finance ledger upgrade |
| `delivery_risks` | TEXT | no | CHECK (length(delivery_risks) <= 2000) | Data migration delay |

### `strategy_link`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` — each investment must have at least one link (several allowed) | 1 |
| `strategy` | TEXT | yes | NOT NULL, CHECK (strategy IN ('Digital Government Strategy', 'Departmental Statement of Strategy', 'Public Service Data Strategy', 'National Cyber Security Strategy', 'Public Service Reform', 'Climate Action Plan')) — UNIQUE (investment_id, strategy) | Digital Government Strategy |

### `approval_decision`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `stage_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `approval_stage(id)` | 1 |
| `submission_number` | INTEGER | yes | NOT NULL, CHECK (submission_number >= 1) — UNIQUE (investment_id, stage_id, submission_number) | 1 |
| `decided_by_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `person(id)` (cannot be the submitter) | 2 |
| `outcome` | TEXT | yes | NOT NULL, CHECK (outcome IN ('Approved', 'Rejected', 'Returned for rework')) | Approved |
| `decision_date` | TEXT | yes | NOT NULL, CHECK (decision_date IS date(decision_date)) | 2026-12-19 |
| `comments` | TEXT | conditional | CHECK (length(comments) <= 2000), required if outcome IN ('Rejected', 'Returned for rework') | Needs clearer risk plan. |
| `conditions` | TEXT | no | CHECK (length(conditions) <= 2000) | Review Q2 spend |

### `cost`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `year` | INTEGER | yes | NOT NULL — UNIQUE (investment_id, year) | 2027 |
| `budget_cents` | INTEGER | yes | NOT NULL, CHECK (budget_cents >= 0) | 25000000 |
| `forecast_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (forecast_cents >= 0) | 24000000 |
| `actual_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (actual_cents >= 0) | 0 |

### `measurable_benefit`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `name` | TEXT | yes | NOT NULL, CHECK (length(name) <= 120) | Processing time |
| `unit` | TEXT | yes | NOT NULL, CHECK (length(unit) <= 50) | hours |
| `starting_value` | REAL | yes | NOT NULL | 12.0 |
| `target_value` | REAL | yes | NOT NULL | 4.0 |
| `target_date` | TEXT | yes | NOT NULL, CHECK (target_date IS date(target_date)) | 2028-06-30 |
| `direction` | TEXT | yes | NOT NULL, CHECK (direction IN ('higher', 'lower')) | lower |
| `responsible_person_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `person(id)` (must be an active person) | 1 |

### `money_benefit`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `benefit_type` | TEXT | yes | NOT NULL, CHECK (benefit_type IN ('Cost saving', 'Cost avoidance', 'New revenue')) | Cost saving |
| `description` | TEXT | yes | NOT NULL, CHECK (length(description) <= 2000) | Lower licence fees |
| `expected_amount_cents` | INTEGER | yes | NOT NULL, CHECK (expected_amount_cents > 0) | 5000000 |
| `achieved_amount_cents` | INTEGER | no | NOT NULL DEFAULT 0, CHECK (achieved_amount_cents >= 0) | 0 |

### `other_benefit`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `benefit_type` | TEXT | yes | NOT NULL, CHECK (benefit_type IN ('Service improvement', 'Citizen or staff experience', 'Compliance', 'Risk reduction')) | Compliance |
| `description` | TEXT | yes | NOT NULL, CHECK (length(description) <= 2000) | Meets audit standard |

### `benefit_measurement`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `measurable_benefit_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `measurable_benefit(id)` | 1 |
| `measurement_date` | TEXT | yes | NOT NULL, CHECK (measurement_date IS date(measurement_date)) — UNIQUE (measurable_benefit_id, measurement_date) | 2027-03-31 |
| `value` | REAL | yes | NOT NULL | 8.5 |

### `phase`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `name` | TEXT | yes | NOT NULL, CHECK (name IN ('Initiation', 'Design', 'Build', 'Test', 'Deploy', 'Close')) — UNIQUE (investment_id, name) | Initiation |
| `planned_start` | TEXT | yes | NOT NULL, CHECK (planned_start IS date(planned_start)) | 2027-01-01 |
| `planned_end` | TEXT | yes | NOT NULL, CHECK (planned_end IS date(planned_end) AND planned_end >= planned_start) | 2027-03-31 |
| `forecast_start` | TEXT | no | CHECK (forecast_start IS NULL OR forecast_start IS date(forecast_start)) | 2027-01-01 |
| `forecast_end` | TEXT | no | CHECK (forecast_end IS NULL OR (forecast_end IS date(forecast_end) AND forecast_end >= forecast_start)) | 2027-04-05 |
| `actual_start` | TEXT | no | CHECK (actual_start IS NULL OR actual_start IS date(actual_start)) | 2027-01-04 |
| `actual_end` | TEXT | no | CHECK (actual_end IS NULL OR (actual_end IS date(actual_end) AND actual_end >= actual_start)) | 2027-04-02 |
| `status` | TEXT | yes | NOT NULL, CHECK (status IN ('Not started', 'In progress', 'Complete')) | Not started |

### `staff_need`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `phase_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `phase(id)` | 1 |
| `job_type` | TEXT | yes | NOT NULL, FOREIGN KEY to `available_staff(job_type)` (repeats allowed) | Developer |
| `fte_required` | REAL | yes | NOT NULL, CHECK (fte_required > 0) (fractional FTEs allowed) | 1.5 |

### `available_staff`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `job_type` | TEXT | yes | NOT NULL, UNIQUE, CHECK (job_type IN ('Developer', 'Business Analyst', 'Project Manager', 'Architect', 'Tester', 'Change Manager')) | Developer |
| `fte_available` | REAL | yes | NOT NULL, CHECK (fte_available >= 0) | 6.0 |

### `review`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `investment_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `investment(id)` | 1 |
| `months_after_go_live` | INTEGER | yes | NOT NULL, CHECK (months_after_go_live IN (6, 12)) — UNIQUE (investment_id, months_after_go_live) | 6 |
| `review_date` | TEXT | conditional | CHECK (review_date IS NULL OR review_date IS date(review_date)) — required once the review is done | 2028-01-15 |
| `reviewer_id` | INTEGER | conditional | FOREIGN KEY to `person(id)` — required once the review is done | 4 |
| `findings` | TEXT | yes | NOT NULL, CHECK (length(findings) <= 2000) | On target for savings. |
| `lessons` | TEXT | yes | NOT NULL, CHECK (length(lessons) <= 2000) | Start testing earlier. |

### `change_history`

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| `id` | INTEGER | yes | PRIMARY KEY | 1 |
| `changed_by_id` | INTEGER | yes | NOT NULL, FOREIGN KEY to `person(id)` | 1 |
| `changed_at` | TEXT | yes | NOT NULL (timestamp) | 2026-12-19 15:30:00 |
| `action` | TEXT | yes | NOT NULL, CHECK (length(action) <= 2000) | Deleted draft investment |
| `investment_id` | INTEGER | no | Nullable so history survives draft deletion | 1 |
| `investment_name` | TEXT | no | CHECK (length(investment_name) <= 120) — kept so deleted drafts remain recognisable | Payroll Modernisation |
| `old_value` | TEXT | no | CHECK (length(old_value) <= 2000) | Draft |
| `new_value` | TEXT | no | CHECK (length(new_value) <= 2000) | (deleted) |

## Relationships

- One `person` owns many `investment`s. Each `investment` has exactly one owner.
- One `investment` has at least one `cost`, at least one `measurable_benefit`, at least one `phase`, and at least one `strategy_link`.
- One `investment` has none or many `money_benefit`s, `other_benefit`s, `review`s, and `approval_decision`s.
- One `measurable_benefit` has none or many `benefit_measurement`s.
- One `phase` has none or many `staff_need`s.
- One `available_staff` job type links to many `staff_need`s.
- One `approval_stage` receives none or many `approval_decision`s.
- One `person` can be named as approver or deputy on none or many `approval_stage`s, make none or many `approval_decision`s, be responsible for none or many `measurable_benefit`s, carry out none or many `review`s, and make none or many `change_history` entries.

## The delete rule (my decision, with my reason)

### `investment` (drafts vs. submitted)

| Link                                                                                      | Rule I chose                  | Why (my reason)                                                                                                                                                                                                                        |
| ----------------------------------------------------------------------------------------- | ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Investment → cost, measurable benefit, money benefit, other benefit, phase, strategy link | **CASCADE - for drafts only** | If an investment is only ever at draft stage, the business will not be overly concerned with keeping records, but would want to understand who deleted it for audit purposes - but the underlying information is not overly important. |
| Investment → approval decision                                                            | **RESTRICT**                  | If an investment got to the first submission stage or beyond - Finance, Investment Boards and auditors would want a full history of decision making.                                                                                   |
| Investment → review                                                                       | **RESTRICT**                  | Reviews only exist after approval and hold findings and lessons learned. It is important for audit purposes to ensure that a record of these reviews are maintained.                                                                   |
| Investment → change history                                                               | **SET NULL**                  | Every draft has a "created" entry. The history must survive the delete for audit and data retention purposes                                                                                                                           |


### `person`
| Link                   | Rule I chose | Why (my reason)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every link to a person | **RESTRICT** | It is important to understand what records are linked to a person - and in this instance that includes `investment.owner_id`, `approval_stage`, `approval_decision.decided_by_id`, `measurable_benefit.responsible_person_id`, `review.reviewer_id`, `change_history.changed_by_id`.  I don't want any of these records to be impacted if a person was to be deleted.<br>2. For ease of transferring the ownership of these records to a new owner in the event the original owner leaves the organisation or role - marking the original owner as inactive enables an easy search for all records that person previously owned and facilitating an efficient change of ownership records transfer.<br>3. For audit and finance purposes we would want to understand who originally owned or approved investment spend |


#### Phase

| Phase → staff need | **CASCADE** | A staff need does not have any meaning on its own if its parent phase no longer exists |
| ------------------ | ----------- | -------------------------------------------------------------------------------------- |

#### `measurable_benefit` 

| Link                             | Rule I chose | Why (my reason)                                                                                                                                                                                                                                                                                                             |
| -------------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Measurable benefit → measurement | **RESTRICT** | Deletion of a measurable benefit that was forecast at investment approval stage would allow for removal of a potential key factor as to why the investment was approved. If post delivery the measurable benefit is not performing well - from a governance and audit perspective it is key that is not able to be deleted. |

#### `approval_stage` 

| Link                      | Rule I chose | Why (my reason)                                                                                                                               |
| ------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Approval stage → decision | **RESTRICT** | A decision records the stage it was made at. It is necessary to maintain the link to understand the approval stage the decision was taken at. |
#### `job type`
|                       |              |                                                                                                                                        |
| --------------------- | ------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| Job type → staff need | **RESTRICT** | A stage links to decisions, and a job type to staff needs. Staff needs use the job type to count capacity so this requires restriction |



## Diagram

```mermaid
erDiagram
    PERSON ||--o{ INVESTMENT : owns
    PERSON ||--o{ APPROVAL_STAGE : "is approver for"
    PERSON ||--o{ APPROVAL_STAGE : "is deputy for"
    PERSON ||--o{ APPROVAL_DECISION : makes
    PERSON ||--o{ MEASURABLE_BENEFIT : "is responsible for"
    PERSON |o--o{ REVIEW : carries_out
    PERSON ||--o{ CHANGE_HISTORY : makes
    APPROVAL_STAGE ||--o{ APPROVAL_DECISION : receives
    INVESTMENT ||--o{ APPROVAL_DECISION : gets
    INVESTMENT ||--|{ COST : has
    INVESTMENT ||--|{ MEASURABLE_BENEFIT : expects
    INVESTMENT ||--o{ MONEY_BENEFIT : expects
    INVESTMENT ||--o{ OTHER_BENEFIT : expects
    INVESTMENT ||--|{ PHASE : has
    INVESTMENT ||--|{ STRATEGY_LINK : supports
    INVESTMENT ||--o{ REVIEW : has
    INVESTMENT |o..o{ CHANGE_HISTORY : "is recorded in"
    MEASURABLE_BENEFIT ||--o{ BENEFIT_MEASUREMENT : has
    PHASE ||--o{ STAFF_NEED : has
    AVAILABLE_STAFF ||--o{ STAFF_NEED : "job type of"
```

## What I changed after testing

Fill this in as you go. It is great material for the "design decisions" section of your CA2 write-up.

| Date | What I changed | Why (what testing showed me) |
|---|---|---|
| [DATE] | [CHANGE] | [REASON] |

## Decisions I made that you did not specify

- Used `snake_case` table and column names (for example `approval_stage`, `budget_cents`, `is_active`, `fte_required`) to match SQLite and the `CLAUDE.md` `_cents` naming rule.
- Added `password_hash` to `person` because `CLAUDE.md` requires hashed passwords (Werkzeug) stored only as hashes.
- Set `CHECK (length(col) <= 120)` on short text/names, `<= 2000` on long text, and `<= 50` on `measurable_benefit.unit` to match `CLAUDE.md` and your confirmation.
- Added `COLLATE NOCASE` on `person.email` and `investment.name` uniqueness constraints to reflect the case-insensitive duplicate rule.
- Used `REAL` for `starting_value`, `target_value`, `value`, `fte_required` and `fte_available` because fractions are allowed.