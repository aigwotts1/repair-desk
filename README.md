# Repair Desk

Repair Desk is a full-stack prototype for reporting and coordinating maintenance in a single apartment building. When several residents report the same leak, the building manager can coordinate one repair while each resident keeps their own report and can see the shared repair status.

## Run the reporting prototype

Use Python 3.10 or later. The prototype uses the Python standard library and stores reports in a local SQLite database.

```sh
python3 app.py
```

Keep the terminal running and open [the local demo](http://127.0.0.1:8000).

1. Submit a sample report as **Maya Rao** and another as **Dev Shah**. Use the same location and different descriptions.
2. Switch to **Ana Lewis**. On one report, select **Create a new incident** and click **Link report**.
3. On the other report, select that incident and click **Link report**.
4. In **Repair incidents**, assign the shared incident to **Sam Patel**.
5. Switch to **Sam Patel**, click **Accept repair**, enter repair notes, and click **Mark repaired**.
6. Switch to each resident. Their own report now shows the same incident number and **Repaired** status. The technician and manager can see the repair notes.
7. As either linked resident, click **Reopen incident**. Both linked reports show **Reopened**, and Sam can accept the follow-up. The manager and Sam can see the earlier repair and reopening in **Repair history**.

Residents can attach one JPEG or PNG up to 2 MiB to a report. Only the author and manager can open it. Technicians can attach one photo to each completed repair. The manager and assigned technician can open it from the repair history, including after reopening.

Use synthetic examples. The account switcher is for local demos and lets anyone with browser access to the demo choose any role.

Assignments and reopened repairs get a 48-hour deadline. The manager and assigned technician see the due time in UTC and an **Overdue** flag when active work passes it. Existing active repairs get their first deadline when the updated app starts.

Run the HTTP tests with `python3 -m unittest discover -s tests`. The GitHub Actions workflow runs the same suite on pushes and pull requests with Python 3.10 and 3.13.

## First-release scope

| Who | What they can do |
| --- | --- |
| Resident | Report a problem with a location, description, and optional photo. Follow the repair from their report and flag that the problem has returned. |
| Building manager | Review reports, link reports about the same problem to one incident, assign a technician, and see which repairs are overdue. |
| Technician | View assigned incidents, accept work, and record what was repaired with an optional photo. |

A **report** is a resident's record of the problem. An **incident** is the shared record of the work. Linking reports preserves each original report. Residents can see the repair status from their own report while other residents' contact details, descriptions, and report photos stay private. Reopening an incident adds a timeline entry and preserves the previous repair.

## Demo for the first release

1. Three residents independently report a leak near the same stairwell.
2. The manager links their reports to one incident and assigns a technician.
3. The technician accepts the job and records the repair. All three residents see the updated status on their own reports.
4. A resident reports that the leak has returned. The incident reopens and the timeline still shows the earlier repair.

The release will include a seeded building and demo accounts so reviewers can repeat this workflow. Automated checks will cover access to private reports, preservation of original reports when they are linked, and preservation of repair history on reopening. The manager dashboard flags active work that passes its due date.

## Project status

The local prototype supports reports with optional photos, shared incidents, technician assignment and acceptance, repair completion with notes and an optional photo, and reopening with a repair history. The manager and technician views flag overdue work. The submission release is planned.

Repair Desk is being built as a solo entry for the Build with Codex 1-Month Build Challenge. The submission will include this repository's commit history, [AGENTS.md](AGENTS.md), a runnable release or live demo, and a Codex Evidence Pack. The pack will map the official lifecycle stages to actual work and record model and reasoning-effort choices with verification results.
