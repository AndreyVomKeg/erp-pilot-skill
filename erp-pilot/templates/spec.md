# Spec — <run-id>

Every requirement `R-n` gets a decision `S-n`. `pilot.py check` looks for a heading of the form `### S-n — R-n: …`;
a section without `S-n` and `R-n` in its heading does not count as a spec.

## Context and repository constraints

- Rules: PR-only / migrations / UI standard — see `state.run.constraints`.
- Affected modules:

## Decisions

### S-n — R-n: <short name>

- **Data:** tables, fields, migration (file name), indexes.
- **Access rights:** roles, row-level security (RLS) policies or their equivalent, server functions/RPC and their checks.
- **UI:** screen/route, a list or dialog following the repository standard, texts in the interface language.
- **Edge cases:** empty data, concurrent edits, rollback.
- **Out of scope:** explicit exclusions.

## Traceability matrix

| R-n | S-n | Tickets | Acceptance check |
|---|---|---|---|
| R-n | S-n | T-n | |
