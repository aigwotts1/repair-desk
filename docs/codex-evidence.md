# Codex Evidence Pack

## 2026-12-09 · Resident reporting prototype

- **Prompt** · “ok continue”. The preceding chat scoped the next slice to a resident submitting a maintenance report and a manager seeing it.
- **Codex use** · Read the README and repository instructions, implemented the local HTTP workflow and SQLite storage, and exercised the routes with automated integration tests.
- **Decision** · Use Python and SQLite for a dependency-free local demo. Derive report ownership from the active demo session and filter resident reads by that ownership.
- **Verification** · Three HTTP tests passed with Python 3.13.7. They covered report creation, isolation between two resident accounts, manager visibility, ownership spoofing, escaped report text, and rejection of blank reports, missing form tokens, and manager submissions.
- **Change** · [HTTP app](../app.py), [workflow tests](../tests/test_reports.py), and [run instructions](../README.md).
- **Model and reasoning effort** · Exact selections were unavailable to the assistant in this session.
- **Official lifecycle stage** · Pending confirmation from workshop materials.
