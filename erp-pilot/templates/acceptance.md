# Acceptance — <run-id>

Closing condition: `pilot.py check` reports no gaps (every `R-n` is `verified` or `dropped` with a reason and has a
row in the table below) and the user has signed off in chat.

## Where it was checked

- Preview: <url>, commit <sha>
- Production: <url>, after merging PR <url> (only at `deep` depth or on request)

## Requirement checks

| R-n | Check step | Where | Result | Screenshot |
|---|---|---|---|---|
| R-n | <check step> | preview / production | ✓ / ✗ | |

## Dropped requirements

| R-n | Reason | Decided by |
|---|---|---|

## Sign-off

- User: <name>, <date>, the wording of the approval.
