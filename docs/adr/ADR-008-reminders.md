# ADR-008: Reminders integration

- **Status:** Proposed / Open
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
The plans do not identify a simple Windows OS calendar integration target.

## Proposed decision
If reminders ship in V1, use in-app reminders, Windows notifications, and `.ics` export rather than direct OS-calendar integration.

## Consequences
Reminders remain optional and off by default, and require a clearly bounded scheduling/notification design.

## Validation / follow-up
Approve or reject the proposal; verify notification behavior and export format during the relevant R3 phase.
