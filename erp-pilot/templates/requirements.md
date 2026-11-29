# Requirements — <run-id>

Source: the user's brief of <date>. Statuses are kept in `state.json` (`pilot.py req list`); this file is the
readable version with context. The `R-n` numbering matches `state.json` and is not reused after a removal.
`pilot.py check` looks here for a table row `| R-n |` for every requirement — fill in the table, not only the state.

## Brief (as received)

> Paste the brief verbatim. Do not edit it — it is the source for the "Source" column.

## Requirements

| No. | Requirement | Kind | Source | Open questions |
|---|---|---|---|---|
| R-n | <one checkable sentence> | functional | brief, paragraph … | |

## Proposed (not from the brief, `proposed`)

| No. | Requirement | Why it is needed | User's decision |
|---|---|---|---|

## Out of scope

- What is explicitly not done in this run, and why.
