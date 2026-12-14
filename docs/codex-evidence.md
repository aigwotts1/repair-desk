# Codex Evidence Pack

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
