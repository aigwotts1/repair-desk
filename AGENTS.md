# Repair Desk

Read README.md before changing product behavior. Keep the first release focused on one building and the resident, manager, and technician workflow.

## Product rules

- Keep resident reports and shared maintenance incidents as distinct records. Linking reports must preserve the original reports and their ownership.
- Enforce access on the server for reports, incidents, and attachments. Residents can read their own reports and the shared status for linked incidents. Technicians can access their assigned work. Managers coordinate work within their building.
- Preserve the previous repair and add a timeline event when an incident reopens.
- Use synthetic data for public fixtures, demos, and screenshots.

## Verification and challenge evidence

- Verify workflow changes through the relevant entry points. Cover report privacy, report linking, and reopening with automated tests as the app is implemented.
- Keep the README accurate about what runs today. Update the instructions when a runnable demo exists.
- Record actual Codex prompts or references, model and effort selections when known, decisions, and verification results as work happens. Link evidence to the relevant change.
