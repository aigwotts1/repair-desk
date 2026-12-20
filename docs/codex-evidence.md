# Codex Evidence Pack

## Reviewer guide

Repair Desk coordinates one repair when several residents report the same issue. The manager links separate reports to a shared incident, the technician records the repair, and residents can reopen it while the earlier notes stay in the timeline.

### Evidence by judging criterion

| Criterion | Evidence to review |
| --- | --- |
| Lifecycle coverage and depth (30) | [Project scope and rules](https://github.com/aigwotts1/repair-desk/commit/77b4462), the dated build log below, [release verification](https://github.com/aigwotts1/repair-desk/commit/40e90e2), and [CI configuration](../.github/workflows/test.yml). |
| Codex capability use and fit (25) | The dated log records how Codex turned the scope into repository rules, implemented role-specific workflows, and verified behavior through HTTP tests and an extracted release. |
| Model and reasoning-effort discipline (20) | The dated log records where the exact settings were unavailable. Add the actual settings and rationale from the original chats if they can be verified. |
| Working result and engineering craft (15) | [Run the seeded demo](../README.md#run-the-demo) and review the [HTTP tests](../tests/test_reports.py) for role isolation, photos, overdue work, and reopening. |
| Problem worth solving and originality (10) | [Shared incident linking](https://github.com/aigwotts1/repair-desk/commit/1a3fbc4) and [reopening with repair history](https://github.com/aigwotts1/repair-desk/commit/625c4a0) show how separate resident reports stay connected to one repair. The demo uses synthetic reports. |

### Demo rehearsal

1. Start with `python3 app.py --demo`. As Ana Lewis, show the two East stairwell reports and the overdue Laundry room repair.
2. Link the two stairwell reports to one incident and assign Sam Patel. Switch to Sam, accept the repair, and mark it repaired with a note.
3. Switch to either linked resident and reopen the stairwell incident. Return to Ana and show the original repair note followed by the reopening in **Repair history**.
4. Run `python3 -m unittest discover -s tests`. The extracted release candidate passed all eight tests on Python 3.13.

### Submission checks

- Confirm the official eight stage names from the workshop materials and map them to the dated entries and commits below.
- Confirm any model and reasoning-effort selections against original chat records.
- The [v1.0.0 reviewer ZIP](https://github.com/aigwotts1/repair-desk/archive/refs/tags/v1.0.0.zip) is public. All nine HTTP tests passed from an extracted copy of that download.

## 2026-12-09 · Resident reporting prototype

- **Prompt** · “ok continue”. The preceding chat scoped the next slice to a resident submitting a maintenance report and a manager seeing it.
- **Codex use** · Read the README and repository instructions, implemented the local HTTP workflow and SQLite storage, and exercised the routes with automated integration tests.
- **Decision** · Use Python and SQLite for a dependency-free local demo. Derive report ownership from the active demo session and filter resident reads by that ownership.
- **Verification** · Three HTTP tests passed with Python 3.13.7. They covered report creation, isolation between two resident accounts, manager visibility, ownership spoofing, escaped report text, and rejection of blank reports, missing form tokens, and manager submissions.
- **Change** · [HTTP app](../app.py), [workflow tests](../tests/test_reports.py), and [run instructions](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-10 · Shared repair incidents

- **Prompt** · “ok move ahead with today task”. The previous chat identified the next slice as letting a manager link multiple resident reports to one incident.
- **Codex use** · Implemented the manager form, SQLite relationship and transaction, resident status display, and HTTP verification.
- **Decision** · Keep the original report records and store links separately. A report can belong to one incident. Creating an incident and linking its first report happen in the same transaction, and retrying an existing link to the same incident succeeds without changing it.
- **Verification** · All five HTTP tests passed. The new tests verified that both residents see the shared incident status while each report stays private, residents cannot create links, and invalid targets or conflicting links leave the original records intact.
- **Change** · [Incident workflow](../app.py), [HTTP tests](../tests/test_reports.py), and [demo instructions](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-12 · Technician assignment and repair completion

- **Prompt** · “continue”. The preceding chat scoped the next slice to manager assignment and technician repair status updates.
- **Codex use** · Added role-specific controls and enforced the status transitions on the server. Recorded repair notes in a separate table so a later repair can retain earlier records.
- **Verification** · All six HTTP tests passed. The new test covered assignment, technician isolation, acceptance, completion, invalid transitions, and the shared status visible on both resident reports.
- **Change** · [Workflow implementation](../app.py), [HTTP tests](../tests/test_reports.py), and [demo instructions](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-13 · Reopening and repair history

- **Prompt** · “continue”. The previous chat scoped this slice to reopening an incident while preserving its repair history.
- **Codex use** · Added the resident action, enforced report ownership on the server, and displayed the repair and reopening timeline for the manager and assigned technician.
- **Decision** · Keep the technician assigned for follow-up. Store each reopening against the completed repair in the same transaction as the status change. Require the repair ID from the current form to prevent a stale request from reopening a newer repair.
- **Verification** · All six HTTP tests passed. The lifecycle test now covers a full follow-up repair, historical notes, both residents seeing the reopened status, and rejection of unrelated, duplicate, and stale requests.
- **Change** · [Workflow implementation](../app.py), [HTTP tests](../tests/test_reports.py), and [demo instructions](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-14 · Private photo attachments

- **Prompt** · “continue”. Photo attachments and access checks were the next item on the project plan.
- **Codex use** · Implemented multipart upload, SQLite photo storage, authenticated retrieval, and a synthetic HTTP test covering both attachment types.
- **Decision** · Keep each photo tied to its original report or repair and save it in the same transaction. Report authors and managers can open report photos. Managers and the assigned technician can open repair photos.
- **Verification** · All seven HTTP tests passed. The new test checked image round-tripping, unsupported and oversized uploads, direct URL access by role, and continued access to earlier repair photos after reopening.
- **Change** · [Photo workflow](../app.py), [HTTP tests](../tests/test_reports.py), and [demo instructions](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-15 · Overdue tracking and test automation

- **Prompt** · “continue”. The project plan listed overdue tracking and CI after private photo attachments.
- **Codex use** · Implemented deadline handling and dashboard feedback, tested the full deadline lifecycle over HTTP, and configured GitHub Actions to run the same suite.
- **Decision** · Use a 48-hour window for each assignment or reopening. Give existing active repairs a deadline on first startup with the updated app. Compute the overdue flag on dashboard load.
- **Verification** · All eight HTTP tests passed locally on Python 3.13. The new test covers future and overdue deadlines, both work views, completion, reopening, and resident visibility. The hosted workflow awaits its first push.
- **Change** · [Deadline handling](../app.py), [HTTP tests](../tests/test_reports.py), and [CI workflow](../.github/workflows/test.yml).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-16 · Seeded reviewer demo

- **Prompt** · “ok continue”. The project plan called for a seeded demo and regression testing after overdue tracking and CI.
- **Codex use** · Added the demo entry point, populated synthetic cases, and verified the running app over HTTP.
- **Decision** · Give every demo launch a fresh temporary SQLite database. Seed two unlinked reports for the same issue, an overdue job, and a completed repair ready to reopen.
- **Verification** · All eight HTTP tests passed. A separate smoke check of the running demo verified that the manager sees both duplicate reports and the overdue flag, Noor sees her assigned work, and Dev can reopen his repaired incident while Maya cannot see that report.
- **Change** · [Demo data and startup](../app.py) and [reviewer walkthrough](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## 2026-12-17 · Runnable reviewer release

- **Prompt** · “next”. The project plan identified a runnable release after the seeded reviewer demo.
- **Codex use** · Prepared the release instructions and packaged the tracked source as a versioned ZIP.
- **Decision** · Ship the local seeded demo as source. It runs with the Python standard library, and the archive includes the walkthrough, evidence log, and tests.
- **Release verification** · Reproduce with `python3 -m unittest discover -s tests` from the extracted project folder. The demo entry point is `python3 app.py --demo`.
- **Change** · [Reviewer instructions](../README.md) and [HTTP tests](../tests/test_reports.py).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.

## Demo navigation redesign

- **Request** · Make the demo easier to use with a Home button, header, footer, and clear role responsibilities.
- **Change** · Home groups the demo accounts by role. Dashboards identify the active account and provide shortcuts to the sections each role uses.
- **Verification** · All nine HTTP tests passed, including the new check for Home navigation and returning to the current dashboard.
