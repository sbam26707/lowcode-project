# IT Investment Tracker: Application Specification

**Target users:** Large Irish Public Sector Organisations
**Version:** 0.4 (28 December 2026)

| Version | Date | What changed |
|---|---|---|
| 0.2 | 3 November 2026 | First version, written as a proof of concept |
| 0.3 | 19 December 2026 | Added the CA2 requirements: login, tests, Docker, security scan, deployment and governance |
| 0.4 | 28 December 2026 | Renamed from proof of concept to application specification. Matched to the data model: deputies, cancelling, deleting drafts and strategy tags. Settled most assumptions |

---

## 1. Purpose

Build a web application that lets a large Irish public sector organisation track its IT investments from business case through approval, delivery and benefits realisation. The tracker records each investment's **Name, Owner, Approval, Cost, Value, Timeline, Capacity, Plan and Realisation**.

The finished application must be deployed, show the complete workflow end to end and be easy to run locally. It uses fictional data only and is not approved for use with real investment data.

It is also the submission for the CA2 Application Development Project (CCT College Dublin). Version 0.3 therefore added what that brief requires and v0.2 excluded: working authentication, a deployed and reachable application, a Dockerfile, automated tests, a security scan that is acted on, a governance policy and an incremental Git history. Where this document and the CA2 brief conflict, the brief wins. See Section 16 for the stakeholder and success criteria.

## 2. Scope

**In scope**
- Individual IT projects only, held in a flat list (no programmes, no hierarchy).
- Five-stage sequential approval workflow with a recorded decision at each stage, and a named deputy for each approver.
- Cancelling submitted investments, and deleting drafts that were never submitted.
- Cost tracking as budget vs actual vs forecast.
- Value captured as financial benefits, non-financial benefits and strategic alignment, with at least one quantified metric required.
- Timeline by phase, with automatically calculated RAG status.
- Delivery resource capacity in FTEs, by phase and role, checked against an organisation-wide pool.
- Delivery plan as structured fields.
- Value (benefits) realisation tracking and post-implementation reviews.
- Three dashboards in one shared view.
- Audit trail of changes.
- Login with seeded fictional user accounts, hashed passwords and role-based permissions enforced on the server (replaces the v0.2 role switcher).
- Pre-loaded fictional sample data.
- Deployment to a hosted environment reachable by the marker, using a working Dockerfile.
- Automated tests that pass, covering business rules, permissions and validation.
- A security scan with findings recorded, fixed or accepted with reasons.
- Deployment documentation sufficient for someone else to redeploy.
- A governance policy and a monitoring and audit approach for the live application.

**Out of scope**
- Self-service registration, email-based password reset and single sign-on (users are seeded; there is no user management screen).
- Programme or portfolio hierarchy.
- Document attachments or file uploads.
- Structured risk and issue logs (risks and dependencies are text within the plan).
- Per-role dashboard views (one shared view only).
- Administrator editing of RAG thresholds (they are fixed in the app).
- Integrations with finance, HR or other external systems.
- Dark theme, and layouts for tablet or mobile (desktop and light theme only).

## 3. Users and roles

There are four user groups. Users sign in with a seeded fictional account (email address and password); the signed-in user's role decides what they can see and do. There is no role switcher. Demo credentials are listed in the README and are for fictional users only.

| Group | Main job in the tracker |
|---|---|
| Investment owners | Create and update their investments, submit for approval, rework when sent back, record plan, cost, timeline and resource data. |
| PMO / portfolio team | Review and maintain the portfolio, manage the capacity pool, oversee delivery health. Includes the Portfolio Manager approval stage. |
| Finance | Validate costs, record actuals and forecasts, give Finance Sign-off. |
| Senior leadership / Investment Board | View dashboards; the Investment Board gives final approval. |

**Approvers (named people the seeded accounts must include):** Head of Department, Portfolio Manager, Finance Director, CIO (or Enterprise Architect), Investment Board member.

**Permissions:**
- Owners can edit only their own investments, and only while the investment is in Draft or Returned for rework. After approval they can update forecast and actual phase dates, measurements, achieved benefit amounts and reviews on their own investments.
- Approvers can act only on the stage currently assigned to them. Each stage has a deputy, who decides when the approver submitted the investment. Nobody can approve their own submission.
- PMO can view everything, edit capacity pools, and update phase dates, achieved benefit amounts and reviews on any investment. They can record measurements on any approved investment.
- Finance can edit actual and forecast cost figures and achieved benefit amounts on any investment.
- Leadership is read-only, apart from decisions by those who are approvers or deputies.
- Only the owner or the PMO can cancel an investment.

## 4. Technology

- **Language and framework:** Python with Flask.
- **Templates:** Jinja2 with server-rendered pages. Plain CSS, styled as described in Section 4.1. Charts may use Chart.js or similar loaded from a CDN.
- **Storage:** SQLite using the built-in `sqlite3` module (no SQLAlchemy). The database is built from numbered SQL files in `schema/`, applied with `tools/migrate.py`. A seed script loads the sample data. The full data model is in `docs/data-model.md`.
- **Authentication:** login and logout with seeded accounts. Passwords are stored hashed (for example with Werkzeug's password hashing), never in plain text. The signed-in user is held in the Flask session, and the session secret key comes from an environment variable, never from the repository. Every route checks the user and their permissions on the server.
- **Secrets:** no credentials, keys or real data in the repository or in any AI tool. Configuration is read from environment variables, with a documented `.env.example`.
- **Containerisation:** a working `Dockerfile` that builds and runs the app, with the SQLite database on a persistent volume or equivalent so data survives restarts.
- **Deployment:** hosted on a platform to be chosen and justified in the write-up (the choice is recorded in Section 15), reachable by the marker at the submission deadline.
- **Testing:** automated tests, written with `unittest` and also runnable with `pytest`, for the business rules in `logic.py`, permission checks, validation and the audit trail, run with a single documented command.
- **Security scanning:** a static analysis scan and a dependency scan (for example Bandit and pip-audit), output saved in the repository, with a findings log of what was fixed and what was accepted and why.
- **Run instructions:** install with `pip install -r requirements.txt`, set the environment variables listed in `.env.example`, apply the database files with `python tools/migrate.py app.db`, then start with `flask run` (or `python app.py`). A short README must explain this.
- **Conventions:** currency in euro (€), amounts exclusive of VAT, dates shown as DD/MM/YYYY.

### 4.1 Front end look and feel

- **Overall style:** a government-service look for forms, tables and detail pages: plain, high-contrast, clearly labelled inputs, generous spacing, no decorative clutter. The dashboard home page uses dashboard-style summary cards and charts on top of that same plain foundation.
- **Branding:** a neutral placeholder application name and a restrained neutral palette (greys and one accent colour). No logo required. RAG colours (red, amber, green) must also be conveyed by text or icon, never by colour alone.
- **Theme:** light theme only. No dark mode.
- **Devices:** desktop only. Layouts target a typical desktop browser width; tablet and mobile layouts are not required.
- **Accessibility:** must meet **WCAG 2.1 AA** (the standard Irish public sector bodies follow through EN 301 549). This includes sufficient colour contrast, full keyboard navigation with visible focus, semantic HTML with proper headings and landmarks, labels associated with every form field, clear error messages, and text alternatives for charts (for example a data table or summary beneath each chart).

## 5. Data model

### 5.1 Investment (core record)
- Name (required, unique)
- Owner (a user)
- Short description
- Overall approval status: Draft, In approval, Approved, Rejected, Returned for rework, Cancelled
- Created and last updated dates

### 5.2 Approval
One record per stage per investment, in this fixed order:

1. **Business Case**, approved by the Head of Department
2. **Portfolio Manager review**, approved by the Portfolio Manager (early gate)
3. **Finance Sign-off**, approved by the Finance Director
4. **Technical / Architecture Review**, approved by the CIO or Enterprise Architect
5. **Investment Board**, final approval

Each stage record holds: stage name, named approver, status (Pending, Approved, Rejected, Returned for rework, Not yet reached), decision date, comments, and conditions attached to the approval.

### 5.3 Cost
Per investment, per financial year (January to December), with three figures: **Budget**, **Actual** and **Forecast**. Totals are calculated. Variance (forecast minus budget) is shown as a figure and a percentage.

### 5.4 Value
- **Financial benefits:** entries with a type (cost saving, cost avoidance, new revenue), description and amount.
- **Non-financial benefits:** entries with a category (service improvement, citizen or staff experience, compliance, risk reduction) and description.
- **Strategic alignment:** a free-text statement plus one or more tags linking the investment to organisational or national priorities (for example a digital strategy or departmental statement of strategy). **At least one tag is required** before an investment can be submitted.
- **Quantified metrics (benefits):** each has a name, unit, baseline, target, target date and **benefit owner**. **At least one quantified metric is required** before an investment can be submitted for approval.

### 5.5 Timeline
An investment has an ordered list of **phases**, chosen from a fixed set: Initiation, Design, Build, Test, Deploy, Close. Each can be used once per investment. Each phase has:
- Planned start and planned end
- Forecast start and forecast end
- Actual start and actual end (when known)
- Status: Not started, In progress, Complete

### 5.6 Capacity (delivery resource)
Resource demand rows hold: investment, phase, **role**, and **FTEs** required. Roles are a fixed list (Developer, Business Analyst, Project Manager, Architect, Tester, Change Manager). Internal staff, contractors and vendors are **not** tracked separately.

The **capacity pool** is a single organisation-wide table: role and FTEs available. Managed by the PMO.

### 5.7 Plan
Structured fields (separate inputs, no file attachments):
- Approach
- Scope (in and out)
- Deliverables
- Assumptions
- Dependencies (text)
- Risks (text)

### 5.8 Realisation
- **Measurements:** for each quantified metric, periodic records of date and actual value (for example quarterly).
- **Realisation status per benefit**, calculated automatically (see Section 8).
- **Post-implementation reviews:** scheduled 6 and 12 months after go-live, each holding review date, reviewer, findings and lessons learned.

### 5.9 Audit log
One row per change: timestamp, user, investment (including its name, so a deleted draft can still be recognised), field or area changed, old value, new value.

## 6. Approval workflow

- Stages run **strictly in sequence**. Only the current stage's approver, or their deputy where the approver submitted the investment, can act.
- At each stage the approver can:
  - **Approve:** moves the investment to the next stage; records approver, date, comments and any conditions.
  - **Reject:** requires comments; the investment status becomes Rejected.
  - **Return for rework:** requires comments; the investment goes back to the owner, who edits and resubmits.
- On resubmission after rework, the workflow restarts at the stage that returned it (to be checked with the portfolio office, see Section 15). Earlier approvals are kept visible in the history.
- When the Investment Board approves, the investment status becomes Approved.
- An investment cannot be submitted unless it has at least one quantified metric, at least one phase, cost figures and at least one strategy tag.
- **Cancelling:** an investment that is In approval, Returned for rework or Approved can be cancelled. A reason is required and is recorded in the audit log.
- **Deleting:** only a draft that was never submitted can be deleted. The audit log keeps a record of it. Submitted investments can never be deleted.
- The investment page shows the full approval history: stage, approver, decision, date, comments, conditions.

## 7. Timeline RAG (automatic)

**Slippage** for a phase or for go-live is: forecast end date (or actual end date if complete) minus planned end date, in days. Early or on-time counts as zero.

| RAG | Rule |
|---|---|
| Green | On plan, or less than 1 week late (under 7 days) |
| Amber | 1 week or more and less than 3 weeks late (7 to 20 days) |
| Red | 3 weeks or more late (21 days or more) |

Thresholds are **fixed in the code**, not editable in the app.

Two RAG statuses are shown for every investment:
1. **Current phase RAG:** based on the phase currently In progress (or the next phase if none is in progress).
2. **Final go-live RAG:** based on the end date of the final deploy phase against its plan.

## 8. Value realisation status (automatic)

Each quantified metric gets a status calculated from the latest measurement against target:

| Status | Rule |
|---|---|
| Not Started | No measurement recorded yet |
| On Track | Latest measurement is at or ahead of the expected trajectory toward the target |
| Partially Realised | Latest measurement is between 25% and 99% of the target but behind trajectory |
| Fully Realised | Latest measurement meets or exceeds the target |
| Not Realised | Target date has passed and the latest measurement is under 25% of target |

A metric that is behind trajectory and under 25% of target, but has not reached its target date, is shown as Partially Realised.

For metrics where lower is better (for example processing time), the comparison is inverted. Each metric records a direction: "higher is better" or "lower is better".

## 9. Capacity checking

- Demand is calculated per role per calendar month by summing the FTEs of all phases (across **all investments combined**, leaving out Rejected and Cancelled ones) that overlap that month, using forecast dates.
- Demand is compared with the organisation-wide pool for that role.
- Where demand exceeds the pool, the app **flags over-allocation**: a warning on the capacity page showing role, month, demand, pool and shortfall, and a warning badge on any investment contributing to it.

## 10. Dashboards

One shared view (a dashboard page with three sections or tabs) visible to all roles. Rejected and Cancelled investments are left out of the cost totals.

1. **Portfolio overview:** total budget, actual and forecast; variance; count of investments by approval status; list of investments with owner, current approval stage, cost variance, current-phase RAG and go-live RAG.
2. **Benefits view:** target vs realised benefits across the portfolio (financial totals and metric-level progress); count of benefits by realisation status; upcoming post-implementation reviews.
3. **Approval pipeline:** a visual of the five stages with the investments currently sitting at each, and the number of days each has been waiting at its current gate.

## 11. Pages and navigation

- **Header:** app name, current user and role shown, login and logout.
- **Dashboard** (home).
- **Investments list:** sortable, filterable by status, owner and RAG; button to create a new investment.
- **Investment detail:** tabs for Overview, Approval, Cost, Value, Timeline, Capacity, Plan, Realisation, and History (audit log).
- **Capacity pool:** PMO-editable table of roles and FTEs, plus the over-allocation report.
- **Audit log:** a filterable list of all changes.

## 12. Audit trail

Every create, update and delete of an investment, cost, value, phase, resource, plan, measurement or approval decision, and every cancellation, writes an audit row. Audit rows are read-only and visible on each investment's History tab and on the global Audit log page.

## 13. Sample data

Seed **8 to 10 fictional investments** (no real organisations, people or products) with a realistic Irish public sector flavour, for example a case management system, a citizen portal, a network refresh, a data platform, an HR system replacement, a cyber security uplift and a records digitisation project. The set must include:
- Investments at every approval stage, plus at least one Rejected and one Returned for rework.
- A mix of Green, Amber and Red for both current-phase and go-live RAG.
- At least one live (post go-live) investment with several quarterly measurements, showing different realisation statuses.
- At least one over-allocated role in a future month.
- Cost variances both over and under budget.
- Audit log entries and approval history comments with conditions on some approvals.

## 14. Acceptance criteria and definition of done

The application is **done** when it runs locally and in its deployed form, is working and demonstrable, **every step of the demo script below passes**, and the CA2 repository requirements in items 14 to 20 and the later additions in items 21 to 24 are met. Documentation is a README and the deployment, security and governance documents listed below (see items 11, 12 and 17 to 19).

1. Signing in as different seeded users changes the current user and what actions are available; an unauthenticated visitor can only reach the login page.
2. As an owner, create an investment, add at least one quantified metric, phases, cost and resource demand, and submit it.
3. Submission is blocked if there is no quantified metric.
4. Approve the investment through all five stages as each named approver, in order; an out-of-order approver cannot act.
5. Reject one investment and return another for rework, each with a comment; the owner can see the comments and resubmit.
6. Changing a phase's forecast end date changes the RAG status according to Section 7.
7. Adding demand that exceeds the pool for a role in a month triggers an over-allocation flag.
8. Adding a measurement changes the benefit's realisation status according to Section 8.
9. All three dashboard sections show correct figures from the data.
10. Every change appears in the audit log with user, time, old and new values.
11. The app starts locally with the documented commands and loads the sample data.
12. A README is included with setup instructions, a list of the sample roles and people, and a short walkthrough of the demo script.
13. The front end meets the look and feel and WCAG 2.1 AA requirements in Section 4.1 (contrast, keyboard navigation, labels, headings, and RAG not conveyed by colour alone).

**CA2 repository and responsibility requirements**

14. Authentication works: wrong credentials are refused, passwords are hashed, and direct requests to protected URLs by the wrong role are rejected by the server.
15. Automated tests pass with one documented command, and cover the RAG rules, realisation status rules, capacity check, approval order and permissions. The README states what the tests do not cover and why.
16. The Dockerfile builds and the container runs the app with persistent data.
17. Security scan output is committed, with a findings log recording what was found, what was fixed, and what was accepted and why.
18. Deployment documentation allows someone else to redeploy the app from the repository, and the app is reachable by the marker at the submission deadline.
19. A governance policy is in the repository covering ownership, access, change control, data retention, incident response, and what the audit trail would show after an incident.
20. The Git history shows incremental, meaningful commits (not a single commit), and no secrets appear anywhere in it.

**Added in v0.4 on 28 December 2026**

21. A deputy can decide at their stage when the approver submitted the investment, and nobody can approve their own submission.
22. Submission is blocked if there is no strategy tag.
23. An owner or the PMO can cancel a submitted investment only by giving a reason, which appears in the audit log. The investment then leaves the cost totals and capacity demand.
24. A draft that was never submitted can be deleted and its audit record remains. Deleting a submitted investment is refused.

## 15. Decisions and open items

**Settled**

1. Amounts are in euro, exclusive of VAT.
2. Cost is recorded per financial year, January to December.
3. The phases are Initiation, Design, Build, Test, Deploy and Close.
4. Storage is SQLite, using the built-in `sqlite3` module.
5. Permissions are as listed in Section 3.
6. Reject ends the workflow. Return for rework sends the investment back to the owner.
7. Post-implementation reviews are scheduled at 6 and 12 months after go-live.
8. The job types for resources are a fixed list. Strategy tags are a suggested list, and others can be typed in.
9. Branding is a neutral placeholder name and palette (no specific organisation colours or logo).
10. Users are seeded and fictional, and log in with an email address and hashed password. There is no registration, password reset or single sign-on.
11. Tests are written with `unittest` and also run under `pytest`. Scanning uses Bandit and pip-audit.
12. Rejected and Cancelled investments are left out of cost totals and capacity demand.

**To check with the portfolio office**

13. On resubmission after rework, approval restarts at the stage that returned the investment.
14. The realisation status rules in Section 8, including the 25% cut-off.
15. Capacity demand is calculated monthly using forecast dates.

**Still open**

16. Hosting platform: to be chosen and justified against scalability, vendor lock-in, total cost of ownership and maintainability (owner to record the choice and reasons here).

---

## 16. Stakeholder and success criteria

### Stakeholder

The main stakeholder is the portfolio office for IT investments in a large Irish public sector organisation (not named for confidentiality). The portfolio office includes PMO, finance business partner, IT business partners and others. The office is responsible for the portfolio management of a large quantity of IT investments with significant budgets, including business case management, approval stage gates, funding, value management, budget management and so on. Approvers and Business Case owners are related stakeholders - but not the main stakeholder for the solution.

### Problem

The portfolio office tracks IT investments in siloed Excel files without any single end to end solution from business case creation through to value realisation. There is no single view of the portfolio, and the files have no approval flow. The lack of an automated approval flow significantly weakens budget and audit controls. It also makes effective portfolio management difficult, as there is no single source of truth to support decision making such as investment trade offs, value based decision making and capacity planning. The siloed nature of the data also requires a large volume of manual chasing on approvals. Each week, the Portfolio Management Officer searches by hand for investments that have waited more than a week for approval, then emails each approver. They then need to contact each of the approvers to get updates, and will often have to contact the approver on multiple occasions. It is estimated that this takes approximately 7 hours a week.

### Success criteria

Each criterion answers a problem described above. The needs were set in v0.2 of this specification on 3 November 2026 (commit `3885656`), before the first version of the app was committed on 15 November 2026 (`a6e2b61`). The criteria were regrouped by problem and reworded on 28 December 2026, and the last column shows when each need or measure was set. Login was added in v0.3 on 19 December 2026 .

| Problem | The application must | Measure of success | Date set |
| --- | --- | --- | --- |
| No single source of truth | Hold every investment in one place, with cost, status and approval stage in one view | The office can report total budget, forecast and status without opening a spreadsheet | Need: 3 Nov. Measure: 28 Dec |
| No approval flow | Take each investment through five approval stages in order, recording who decided, when and any comments | No stage can be skipped, and every decision is traced to a named approver | 3 Nov |
| Approvals chased by hand | Show what is waiting at each stage, and for how many days | Approvals over seven days old are found in under [target] minutes, and weekly chasing falls from about 7 hours to [target] | Need: 3 Nov. Measure: 28 Dec |
| Weak budget and audit controls | Require a login, limit actions by role, and log every change with user, time, and old and new values | Any figure can be traced to the person who changed it | Change log: 3 Nov. Login: 19 Dec |
| Staff demand not compared with staff available | Compare demand across all investments with available staff, by role and month | Every over-allocated role and month is flagged | 3 Nov |
| Benefits not tracked to value realisation | Require a measurable benefit before submission, then compare results with the target | Every measurable benefit shows its current status against target | 3 Nov |

