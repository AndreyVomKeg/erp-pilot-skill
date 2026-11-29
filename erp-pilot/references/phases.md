# ERP Pilot phases: input, output, depth

Read the section of a phase before starting it. Phase statuses in `state.json`: `ahead` → `active` → `done` | `skipped`.
Transitions happen only through `pilot.py phase <id> start|done|skip`. `done` runs the traceability check for that
phase (column "`done` check") and refuses when there are gaps; `skip` works only for the active or the next phase
and never for `requirements` and `acceptance`.

## Summary table

| # | Phase (`id`) | Input | Output (required artifact) | `done` check | Semi-automatic gate |
|---|---|---|---|---|---|
| 1 | Preflight (`preflight`) | brief, repository access | branch `pilot/<run-id>`, `state.json`, constraints, helpers, published dashboard | — | no |
| 2 | Requirements (`requirements`) | brief | every `R-n` in state with a `source`; a row `\| R-n \|` in `requirements.md` | ≥1 requirement, each with a source and a table row | **yes** — the `R-n` list is confirmed |
| 3 | Briefing (`briefing`) | the `R-n` list | answers in the requirements' `note`; no unclear `R-n` left | same as Requirements | no (the questions are a stop in themselves) |
| 4 | Spec (`spec`) | `R-n` without open questions | every live `R-n` has `spec: S-n` and a heading `### S-n — R-n` in `spec.md` | + a spec and a heading for every `R-n` | no |
| 5 | Plan (`plan`) | `spec.md` | `plan.md`, tickets `T-n` with `requirements`, `R-n` → `planned` | + a live ticket for every `R-n`, an `R-n` for every `T-n` | **yes** — before publishing to the tracker |
| 6 | Development (`development`) | the agreed plan | commits/PR, tickets in `review` or `done` | + no tickets in `todo`/`in_progress` | no |
| 7 | Code review (`code_review`) | PR | a review report along two axes; findings → `T-n` | + all tickets `done`/`dropped` | no |
| 8 | Acceptance (`acceptance`) | review closed | `acceptance.md`, `R-n` → `verified`/`dropped` | + every `R-n` `verified`/`dropped` with a reason and a row in `acceptance.md` | **yes** — the user's sign-off |

## Depth

| What | `light` | `normal` | `deep` |
|---|---|---|---|
| Briefing | blocking questions only | questions on every unclear `R-n` | a full interview (the `interview` role skill), the project's glossary/ADRs |
| Spec | a table `R-n → decision` + minimal `S-n` sections | the whole `spec.md` | + data schema, access matrix, edge cases, migrations as a separate part |
| Plan | 1–3 tickets, no publishing to the tracker | tickets with dependencies, published after the gate | + risk assessment, rollout order, rollback |
| Development | one PR | one PR, commits per `T-n` | a PR per ticket, UI screenshots before/after |
| Code review | the "standards" axis | both axes | both axes + a regression test for every fix |
| Acceptance | a check against the `R-n` list | + steps on the preview, screenshots | + a check on production after the merge, a changelog entry |

## Phase details

### 1. Preflight — launch prompt

Show one choice prompt (up to three questions) if the answers do not follow from the user's request. The options
are exactly these:

**Mode** — "Where should I stop and ask you?"
- `Manual` — a pause after each of the eight phases; maximum control.
- `Semi-automatic` (default) — stops only at the gates: after the requirements list, on questions about the brief,
  after the plan, before the acceptance sign-off.
- `Automatic` — blockers and the final report only; code is written without intermediate approvals.
  Warn in the option text: this mode switches off the gates after Requirements and Plan — what remains is the
  Acceptance sign-off and the ban on merging a PR without the user's word.

**Depth** — "How detailed should the artifacts and checks be?"
- `Light` — blocking questions only, 1–3 tickets, one PR, a review against standards.
- `Normal` (default) — questions on every unclear requirement, a full spec, tickets with dependencies, a two-axis
  review.
- `Deep` — a full interview with glossary/ADRs, data schema and access matrix, a PR per ticket, regression tests,
  a check on production.

**Service files** (only if the main-branch protection does not let you decide yourself) — "What should happen to
the `.pilot/` folder at merge?"
- `Keep as a log` — the run artifacts land in the main branch together with the code.
- `Remove before merge` — the last commit of the PR removes `.pilot/`; the dashboard stays available where it was
  published.

Record the choice: `pilot.py init --mode … --depth …` and `pilot.py set --constraint ".pilot/: <decision>"`.
If the user named the mode in words ("by hand", "on your own", "go deeper"), map it and do not show the prompt.

### 1. Preflight — checklist

Find out and record with `pilot.py set --constraint "<rule>"` each item that applies (sources: README, CONTRIBUTING,
`docs/`, branch protection settings, CI workflows):

- the main branch and its protection: PR-only, required checks, merge type, branch deletion;
- which checks CI runs (types, unit, e2e, migration lint) and which of them must be green before review;
- rules for migrations and server functions: who applies them and when, idempotency, explicit grants on new objects;
- the UI standard: design system or guide, list and dialog components, interface languages and the localization
  method;
- deploy and preview: where production is built from, whether PRs get a preview, the limit on preview branches;
- service files: whether `.pilot/` is allowed in the main branch (see SKILL.md, "Run artifacts");
- the repository's roadmap (`ROADMAP.md`, `docs/ROADMAP.md`, `docs/PLAN*.md`): read it in full, find the stage and
  step for the brief, check that the preceding steps are closed or that the brief clearly does not need them; record
  `--constraint "Roadmap: stage N, step N.m (<file>); outside the step → proposed and parking lot"`. Open owner
  decisions from the roadmap that the step depends on are the first Briefing questions;
- a layer registry (`docs/LAYERS.md` or a similar "core / rules / model" document): name the layer of the brief and
  record `--constraint "Layer: core | rules | model (<file> §N)"`. If the brief moves a topic to a layer other than
  the one the registry states, that is the first Briefing question, not a decision of the run; if the owner agrees,
  the registry and the ADR are updated in the same PR;
- helper skills from your skill catalogue for the roles `interview`, `tickets`, `review`, `diagnose`, `design` →
  `pilot.py set --helper role=name`. Record only skills that are actually installed.

Phase card: "Setting up the repo and the dashboard".

### 2. Requirements
- Atomicity: one requirement is one checkable sentence. Split "and/or" bundles.
- Every `R-n` has: `text`, `source` (a quote or a section of the brief), `kind` (`functional` | `data` | `ui` |
  `security` | `ops`), `status: open`.
- Everything that is not in the brief but is needed to deliver it is `kind: proposed`; at the gate the user accepts
  or removes it.
- Fill in the table in `requirements.md`: `check` looks for a row `| R-n |` for every requirement.
- Gate: the full `R-n` list by area as a chat message (it is already on the dashboard); the prompt is one question,
  "Do you confirm the requirements list?", with the options `Confirm` / `Needs changes` and only a counter in the
  body (`N requirements, M of them proposed`). Do not paste the list into the prompt body and do not mix the gate
  with Briefing questions.
- Phase exit: the user answered "yes" (in the prompt or as text). In `automatic` — continue, but flag it in the
  report.

### 3. Briefing
- Question format: `R-3: <question>` + options. First the questions as text in chat, then the prompt: at most 3
  questions per prompt, each with answer options; long explanations go to chat, not into the prompt body. A text
  answer is accepted.
- Write the answer with `pilot.py req note R-3 "<answer>"`. If the answer changes the requirement, edit `--text` and
  add a log entry.
- Resolve contradictions between `R-n` here, not in Spec.

### 4. Spec
- For every `R-n`, a section `### S-n — R-n: <name>` in `spec.md`: data (tables/fields), access rights (roles,
  access policies, server functions), UI (the screen, a list or dialog following the repository standard), edge
  cases, what is out of scope.
- `pilot.py req set R-n --spec S-n` (the status becomes `specified`).
- Blocker: `pilot.py check --phase spec` lists every `R-n` without a spec or without a heading.

### 5. Plan
- A ticket is vertical: migration + API/function + UI + test in one `T-n`, unless the depth is `deep`.
- Fields: `title`, `requirements: [R-n]`, `depends_on: [T-m]`, `acceptance: [...]`, `status: todo`.
- Publish to the tracker after the gate; URL — `pilot.py ticket set T-n --url`.

### 6. Development
- Before the first commit: `pilot.py ticket set T-1 --status in_progress`.
- Commit: `T-1: <what was done>`. The PR description is a table `T-n → R-n`.
- A ticket handed over for review is `--status review`; set `done` after the findings are closed.
- Do not widen the scope: a new wish from the user → a new `R-n` (`proposed`) and a decision at the next gate.

### 7. Code review
The checklist when no `review` role skill is recorded:
- **Standards:** the repository rules from `constraints` are followed; migrations are idempotent and not on
  forbidden branches; grants on new tables and functions are explicit; the UI uses the standard list/dialog
  components; no secrets in the code; UI texts exist in every interface language of the project.
- **Spec:** every `S-n` is implemented; edge cases are covered; nothing extra was added "along the way".
- Every finding → a `T-n` (a new one, or `status: review` on an existing one). The review is closed when all tickets
  are `done`/`dropped`.

### 8. Acceptance
- `acceptance.md`: for every `R-n` a row `| R-n | step | where | result | screenshot |`.
- `pilot.py req set R-n --status verified` — only after all its tickets are `done`; `dropped` — with `--reason`.
- The user's sign-off is a text message in chat; then `pilot.py phase acceptance done` (it checks traceability
  itself and sets `finished_at`), the final `render`, publication, report.
