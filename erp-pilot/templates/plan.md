# Plan — <run-id>

Tickets are vertical (migration + logic + UI + test) with explicit dependencies. The truth is `state.json`
(`pilot.py ticket list`); tracker issues are created after the gate and get their URL through
`pilot.py ticket set T-n --url`.

## Order

1. T-n → T-m → …

## Tickets

### T-n — <title>

- **Requirements:** R-n
- **Depends on:** —
- **What to do:**
- **Acceptance criteria:**
  - [ ]
- **Risk / rollback:**

## Rollout

- Branch `pilot/<run-id>`, PR into `main`, preview: <url>.
- Migrations: when and by whom they are applied.
