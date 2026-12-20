# Repair Desk

Repair Desk is a full-stack prototype for reporting and coordinating maintenance in a single apartment building. When several residents report the same leak, the building manager can coordinate one repair while each resident keeps their own report and can see the shared repair status.

## Run the demo

Extract the [v1.0.0 release ZIP](https://github.com/aigwotts1/repair-desk/archive/refs/tags/v1.0.0.zip) or clone this repository. In the project folder, run the command below with Python 3.10 or later. Repair Desk uses the Python standard library and SQLite, so there are no packages to install.

```sh
python3 app.py --demo
```

Keep the terminal running and open [the local demo](http://127.0.0.1:8000). Use **Home** to choose a role and **My dashboard** to return to your current account.

1. Choose **Ana Lewis**. In **Building reports**, find the two **East stairwell** reports. Create an incident from one and link the other to that same incident.
2. In **Repair incidents**, assign the stairwell incident to **Sam Patel**. **Noor Ali** already has an overdue **Laundry room** repair in the same list.
3. Switch to **Sam Patel**, accept the stairwell repair, add notes, and mark it repaired. Switch to **Maya Rao** or **Dev Shah** to see the shared **Repaired** status on their own report.
4. As either linked resident, click **Reopen incident** on the stairwell report. Sam can accept the follow-up, and the earlier notes stay in **Repair history**. To try reopening immediately, choose **Dev Shah** and use the already repaired **Courtyard gate** report.

Each `--demo` launch starts with fresh sample data in a temporary database. Run `python3 app.py` without the flag to use the persistent local database, or pass `--database PATH` to choose another file.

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

## Project status

The local prototype supports reports with optional photos, shared incidents, technician assignment and acceptance, repair completion with notes and an optional photo, and reopening with a repair history. The manager and technician views flag overdue work. The runnable release uses the seeded demo described above.

Repair Desk is being built as a solo entry for the Build with Codex 1-Month Build Challenge. The submission will include this repository's commit history, [AGENTS.md](AGENTS.md), a runnable release or live demo, and the [Codex Evidence Pack](docs/codex-evidence.md). The pack will map the official lifecycle stages to actual work and record model and reasoning-effort choices with verification results.
