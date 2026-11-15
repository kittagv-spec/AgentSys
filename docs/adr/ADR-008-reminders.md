# ADR-008: Reminders integration

- **Status:** Accepted (implemented and verified 2026-11-14)
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
The plans do not identify a simple Windows OS calendar integration target.

## Decision
If reminders ship in V1, use in-app reminders, Windows notifications, and `.ics` export rather than direct OS-calendar integration.

## Consequences
Reminders remain optional and off by default, and require a clearly bounded scheduling/notification design.

## Validation / follow-up
- Backend `ReminderScheduler` (interruptible 30 s loop) fires Windows notifications via `plyer` and records `notified_at`; `/api/reminders` CRUD and `/api/reminders/ics` implemented.
- UI: Reminders modal with create, enable/disable, delete, and `.ics` download.
- Verified 2026-11-14: live app created a due reminder and the scheduler marked it notified; pytest smoke tests cover CRUD, ICS content, and due-marking (`app/backend/test_smoke.py`).
- Follow-up: verify the `.ics` import in an external calendar client and add a notification-click action if needed.
