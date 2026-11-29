---
name: erp-pilot
description: "Take an ERP, accounting or admin-portal code change from brief to acceptance: numbered requirements traced to spec, tickets and acceptance checks, guarded phase gates, live dashboard; small fixes take a short path. Triggers: 'run the pilot', 'brief to acceptance'. Not for no-code tasks, single PR reviews or bug diagnosis."
compatibility: Requires Python 3.10+ and git, and a target repository that works with branches and pull requests.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
metadata:
  author: vom-keg
  version: '0.4.0'
  language: en
---

# ERP Pilot — from brief to acceptance

One run = one user brief = one branch and one set of artifacts in the target repository under
`.pilot/<run-id>/`. The source of truth is `state.json`; the dashboard only displays it.
The main rule: **no requirement from the brief gets lost** — every `R-n` ends the run as `verified` or `dropped`
with a reason the user confirmed. Talk to the user and write artifacts in the language of the brief; use interface
terms exactly as they appear on the target product's screens.

`scripts/pilot.py` guards the process itself: phases open in order, `phase <id> done` closes a phase only without
traceability gaps (including the rows in `requirements.md`, `spec.md`, `acceptance.md`), `requirements` and
`acceptance` cannot be skipped, `R-n` statuses only move forward. If the script refuses, fix the gap.
`--force` and `--reopen` — only on the user's explicit word; both are logged and appear in the report.

## Size the task first

Before Preflight, put the brief into one class and name the class to the user in one line:

| Class | Signs | Path |
|---|---|---|
| No pilot | no code changes: a text, an email, a document, a format conversion, a data lookup | the skill is not needed — do the task directly |
| Short path | a code change without migrations or database schema, without access rights or policies, without server functions, secrets or new sections; one screen or scenario, up to five requirements | `references/short-path.md` — no `.pilot/`, no dashboard, no phase gates |
| Full pilot | everything else, and any doubt between the short path and the full pilot | the steps below |

Effort on any path: read only the files the brief touches, and `references/*` only at the start of the phase that
needs them; do not re-read the repository, past runs or artifacts you have already read. A test environment,
screenshots and subagents — only when an `R-n` or the chosen depth requires them.

## Modes and depth

If the user did not name a mode and a depth in the request, show the **launch prompt** in Preflight with the options
and their explanations (texts — `references/phases.md`, "Launch prompt"); do not make the user recall mode names.

| Parameter | Values | What it changes |
|---|---|---|
| Mode | `manual` · `semi-automatic` (default) · `automatic` | manual — a pause after every phase; semi-automatic — at the gates (after Requirements, after Plan, before the Acceptance sign-off) and on any question; automatic — blockers and the final report only |
| Depth | `light` · `normal` (default) · `deep` | The volume of artifacts and checks — `references/phases.md`, "Depth" table |

## Gates and questions: how to show them

A choice prompt is your structured ask-the-user form; if you have none, ask the same question as numbered text in
chat. First post the full material (the `R-n` list, the plan, the questions) as a normal chat message and on the
dashboard. Then show the choice prompt: one or two lines in its body ("21 requirements, 3 of them proposed"), not the
list; one question per gate with the options `Confirm` / `Needs changes`; Briefing questions go in a separate prompt,
up to 3 at a time, each with options. Accept a text answer in chat ("yes", "1 — yes, 2 — read-only", "drop R-5") on
equal terms with the prompt. If the user writes that the prompt does not submit or hangs, repeat the questions as
numbered text, wait for the answer in chat, and do not show a prompt again for that gate.

## Steps

1. **Preflight.** The repository and the `run-id` (`YYYY-MM-DD-short-name`); mode, depth and the fate of `.pilot/` —
   through the launch prompt (`references/phases.md`) unless already given. Go through the Preflight checklist in
   `references/phases.md`: repository rules → `pilot.py set --constraint`, project skills by role →
   `pilot.py set --helper role=name`. If the repository has a roadmap (for example `ROADMAP.md`, `docs/ROADMAP.md`,
   `docs/PLAN*.md`), name the stage and step the brief belongs to and record the constraint
   `pilot.py set --constraint "Roadmap: stage N, step N.m (<file>); outside the step → proposed and parking lot"`;
   if the brief fits no step, ask the user before Requirements. If there is a layer registry (`docs/LAYERS.md` or
   similar), name the layer of the brief — `--constraint "Layer: …"`; moving a topic to another layer is a Briefing
   question. Branch `pilot/<run-id>` from the main branch, `pilot.py init`, `render`, publish the dashboard
   (`references/dashboard.md`), address → `pilot.py set --dashboard-url`. The phase is closed when the user can open
   the dashboard.
2. **Requirements.** Brief → atomic `R-1…R-n` with a source through `pilot.py req add`; the table in
   `requirements.md`. A requirement outside the recorded roadmap step is `kind: proposed` with the note "outside the
   step"; at the gate the user either widens the step or the requirement goes to the roadmap's parking lot, not into
   code. Semi-automatic gate: the list as a chat message, then a short prompt `Confirm` / `Needs changes`.
3. **Briefing.** Questions only about unclear `R-n`, each with its number. Answers → `pilot.py req note`. Format —
   the `interview` role skill, if one is recorded.
4. **Spec.** In `spec.md`, a section `### S-n — R-n: …` for every `R-n` (data, access rights, UI, edge cases);
   `pilot.py req set R-n --spec S-n`.
5. **Plan.** Vertical `T-n` with dependencies and acceptance criteria, each tied to an `R-n`
   (`pilot.py ticket add --req`). Publish to the repository's tracker after the gate. Ticket format — the `tickets`
   role skill, if one is recorded.
6. **Development.** `pilot.py ticket set T-n --status in_progress|review|done`, commits with `T-n` in the subject,
   one PR per run (one per ticket at `deep`). Repository rules (migrations, PR-only, UI standard, UI languages)
   outrank this skill.
7. **Code review.** Two axes: "standards" and "spec compliance". Use the `review` role skill, otherwise the checklist
   in `references/phases.md`. Findings → new or reopened `T-n`, never fixes that bypass tickets.
8. **Acceptance.** The table in `acceptance.md` (a row `| R-n |` with the step, the place, the result and a
   screenshot for every requirement). Gate: the user's sign-off → `pilot.py phase acceptance done` → final render,
   publication, report. If a "Roadmap: …" constraint is recorded, the same PR carries the roadmap update: the step
   status, links to the run and the PR, a changelog line, new parking-lot entries.

Render after every command that changed the state; publish the site at the gates, when a phase closes and at the end
(the same site). Details — `references/dashboard.md`.

## Run artifacts (in the target repository)

```
.pilot/<run-id>/
  state.json           # truth: run, phases, requirements, tickets, log
  requirements.md  spec.md  plan.md  acceptance.md   # from templates/, read by pilot.py check
  dashboard/index.html # output of pilot.py render (do not edit by hand)
```

If the repository rules do not allow service files in the main branch, agree in Preflight: remove `.pilot/` before
the merge or keep it as a log. Decision → `--constraint`.

## What to read and when

- `references/short-path.md` — steps and stop conditions of the short path. Only for the "Short path" class.
- `references/phases.md` — Preflight checklist, phase inputs and outputs, depth, review checklist. At the start of
  each phase.
- `references/dashboard.md` — `state.json` schema, phase card texts, publication. In Preflight and on a render error.
- `scripts/README.md` — `pilot.py` commands and guards. `scripts/pilot.py` — run it, do not retell it.
- `templates/*.md` — copied by `pilot.py init`; fill them in, do not change the heading and table structure.

## Without a skill folder on disk

`pilot.py` finds its templates next to itself. If this skill reached you as text through a connector, write
`scripts/pilot.py`, `templates/*.md` and `assets/dashboard/index.html` unchanged into one temporary folder with the
same relative paths once per session, run the script from there, and delete the folder when the run ends.

## Boundaries

- Do not touch the main branch directly and do not merge a PR without the user's word.
- Do not invent requirements: everything missing from the brief and the Briefing answers is `kind: proposed` plus a
  question.
- Do not promise repository triggers: the dashboard updates with the run's steps, not with repository events.
- The final report is in the user's language: links to the PR and the dashboard, the table `R-n → status`,
  `dropped` items with reasons, every `--force`/`--reopen` from the log.
