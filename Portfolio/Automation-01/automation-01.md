## Business problem

 The Portfolio Management Officer manually searches for portfolio items that are overdue in the approval flow by more than 1 week, and emails each of the approver of the overdue items. This is done weekly and take approximately 1 hour. As I am not yet comfortable setting up automation out of the app - for this first automation - I will create a proxy portfolio list in Google Sheets.
## Trigger

A weekly schedule, so neither a webhook nor a poll. Nothing happens in the app at the moment an item becomes overdue. It becomes overdue as time passes, so no event exists to send a webhook. A webhook would only fit a design that reacts to something like "stage entered", and that wouldn't know when 7 days had passed. The job is a timer, for example every Monday at 08:00 Europe/Dublin, because it replaces a weekly manual task.

The timer starts a job that queries the database (Google Sheet), so it is a scheduled batch rather than a poll of an external system. The scheduler can be Windows Task Scheduler or cron running a script, or a scheduled task in whichever automation tool you choose.

## Steps

1. **Start.** The weekly schedule fires and the job opens the tracker database in read mode.
2. **Find overdue items.** Select investments where `status = 'In approval'` and `today − stage_entered > 7 days`, along with the current stage, the stage name, days waiting, and the owner.
3. **Look up recipients.** For each item, get the approver name and email address. This needs a new `email` column on `users` (or a mapping file), because none exists now.
4. **Group by owner.** One owner with three overdue items gets one email listing all three, not three separate emails.
5. **Send the emails.** Each owner gets a message with the investment name, the stage it’s waiting at, the number of days, and a link to the Approval tab.
6. **Record what was sent.** Write a log entry per email (date, approver, investment, stage), so the job can avoid duplicates and the PMO can see what went out.
7. **Send the PMO a summary.** Email the Portfolio Management Officer a list of the approvers emailed and any failures, so they see the result without searching.
## Failure questions

- What if it fires twice?
    Without protection, owners get duplicate emails. Prevent it by checking the log from step 6 before sending: if an email for the same owner, investment, stage and week already exists, skip it. Making the job idempotent in this way means a retry or an accidental double trigger sends nothing extra. A unique key on (investment, stage, week) in the log enforces it even if two copies run at once.


- What if a step fails halfway?
    **The query fails (step 2). Nothing has been sent, so stop and alert the PMO. It's safe to retry.
    **Some emails send and then one fails (step 5). Record each send as it happens, not at the end. On retry, the job skips the logged ones and tries only the failures. Without that, a retry would re-email the owners who already got a message.
    **The job crashes after sending but before logging. This is the risky gap. The next run could send duplicates. Writing the log entry immediately after each send narrows it, and a small chance of one duplicate is usually acceptable for a reminder.
    **Failures must be visible. The summary to the PMO should list failures, and the job should alert if it doesn't run at all.


- What data crosses a third party, and is any of it personal? 
    **Yes. Owner names and email addresses are personal data under GDPR, and for a public sector body that matters. Each reminder also contains the investment name and the approval status, which may be commercially or politically sensitive even though it isn't personal. What crosses a third party depends on the tools used:

        **An email service or SMTP relay (Microsoft 365, SendGrid and similar) sees recipients, subject and body.
        **A hosted automation platform (Zapier, Make, Power Automate) would also hold the data in its run history, and may process it outside the EU.
        Running it myself (a script on my own server using my own organisation's mail) keeps the data inside my boundary and is the simplest to defend.

## Step 4: Custom webhook handler

**What it adds:** `POST /hooks/overdue-digest` (in `hooks.py`) takes one approver's overdue items, sorts them oldest first, gives the reminder a reference number (`OD-YYYYMMDD-NNNN`) and returns the formatted subject and HTML email.

**How it is run:** locally, tested with curl. It is not connected to the visual workflow.

### Test results

**Confirmed on my machine** (12/12/2026, Windows PowerShell, `curl.exe`, handler run with `python hooks.py` on port 5001):

| Test | Result |
|---|---|
| Valid request, two items | 200 OK, reference `OD-20261212-0001`, oldest item (45 days) listed first |
| Missing fields (`{}`) | 400, lists the missing fields |
| Email `notanemail` | 400, not a valid email address |
| Approver name of 5,000 characters | 400, limit is 100 characters |
| Empty body | 400, body must be a JSON object |

**Additional checks run by the AI assistant (Claude) during development, not repeated by me:**

| Test | Result |
|---|---|
| Investment name of 5,000 characters | 400, limit is 200 |
| Body over 64 KB | 413 |
| Malformed JSON, or no JSON content type | 400 |
| `days_waiting` sent as text | 400 |
| HTML tags in the name | 200, tags escaped so they show as text |
| Same request twice | 200 both times, with two different reference numbers |
| Secret configured but not sent | 401 |

The repeated-request result matters: the handler does not prevent duplicates. That still depends on the send log.
