# Dashboard and the `state.json` schema

The dashboard is a single file, `dashboard/index.html`, into which `pilot.py render` embeds the current `state.json`
(no network requests; it works from disk and as a static site). The template is `assets/dashboard/index.html` with
the placeholder `__STATE__`. Switches: theme (light/dark, kept in page memory only — Web Storage is blocked in
sandboxed previews), language EN/RU, and a "refresh" button that reloads the page. The timer of the active phase is
computed in the browser from `started_at`.

## Render and publication

1. `python3 scripts/pilot.py --dir .pilot/<run-id> render` → `.pilot/<run-id>/dashboard/index.html`.
   Rendering is local and cheap — do it after every command that changed the state.
2. Publish the folder `.pilot/<run-id>/dashboard` as a static site with the site hosting your platform offers
   (site name = the run's `title.en`). On republication update the same site instead of creating a new one.
   The dashboard contains the requirement and spec texts of the target product — publish it only with restricted
   access (a private artifact, protected hosting). If your platform has no site hosting or offers only a public
   link, ask the user in Preflight and record the decision:
   `pilot.py set --constraint "Dashboard: <public | private | local render only>"`. With `local render only`, give
   the user the path to the local file instead of an address.
3. Address → `pilot.py set --dashboard-url <url>`; it is shown in the run card and in the report.
4. Publish at every gate, when a phase closes and at the end — so that the dashboard is current whenever the user
   is asked a question. Between those points a local render is enough.

## `state.json` schema (schema 1)

```json
{
  "schema": 1,
  "run": {
    "id": "2026-10-26-erp-pilot-check",
    "title": {"en": "ERP Pilot check", "ru": "Проверка ERP Pilot"},
    "mode": "semi-automatic",
    "depth": "normal",
    "started_at": "2026-10-26T18:56:00+01:00",
    "finished_at": null,
    "repo": "acme/erp",
    "branch": "pilot/2026-10-26-erp-pilot-check",
    "pr_url": null,
    "dashboard_url": null,
    "constraints": ["PR-only", "migrations are applied by an administrator after the merge"],
    "helpers": {"review": "my-review-skill"}
  },
  "phases": [
    {"id": "preflight", "status": "active", "started_at": "...", "finished_at": null,
     "note": {"en": ["…", "…"], "ru": ["…", "…"]}}
  ],
  "requirements": [
    {"id": "R-1", "text": "…", "source": "brief, paragraph 2", "kind": "functional",
     "status": "open", "spec": null, "tickets": [], "note": null, "reason": null}
  ],
  "tickets": [
    {"id": "T-1", "title": "…", "requirements": ["R-1"], "depends_on": [],
     "acceptance": ["…"], "status": "todo", "url": null}
  ],
  "log": [
    {"at": "2026-10-26T18:56:00+01:00", "phase": "preflight", "event": "run created"}
  ]
}
```

`title.ru` and `note.ru` feed the dashboard's RU switch; `init` copies the English title into `title.ru` unless
`--title-ru` is given.

### Status dictionaries

| Field | Values |
|---|---|
| `phases[].status` | `ahead` · `active` · `done` · `skipped` |
| `requirements[].status` | `open` · `specified` · `planned` · `implemented` · `verified` · `dropped` |
| `requirements[].kind` | `functional` · `data` · `ui` · `security` · `ops` · `proposed` |
| `tickets[].status` | `todo` · `in_progress` · `review` · `done` · `dropped` |
| `run.mode` | `manual` · `semi-automatic` · `automatic` |
| `run.depth` | `light` · `normal` · `deep` |
| `run.helpers` | an object `role → skill name`; roles `interview` · `tickets` · `review` · `diagnose` · `design` |

The phase order is fixed: `preflight, requirements, briefing, spec, plan, development, code_review, acceptance`.
`pilot.py` does not open a phase until the previous one is `done|skipped`, does not close a phase with traceability
gaps and does not let `requirements` and `acceptance` be skipped. `R-n` transitions go forward only (`open →
specified → planned → implemented → verified`), `dropped` from any status with a `reason`; going back needs
`--reopen` and leaves a log entry.

## Phase card texts (defaults; override with `--note-en` / `--note-en-sub`)

| Phase | Title / subtitle |
|---|---|
| preflight | Setting up the repo and the dashboard / Next, the brief becomes requirements, and none of them gets lost before the end |
| requirements | Turning the brief into numbered requirements / Every R-item gets a source and will reach acceptance |
| briefing | Clarifying unclear requirements / Questions are tied to R-numbers |
| spec | Writing the spec / Every requirement gets a decision S-n |
| plan | Building the plan and tickets / Vertical T-items with dependencies and acceptance criteria |
| development | Implementing tickets / Commits per T-item, one PR per run |
| code_review | Two-axis code review / Repo standards and spec compliance |
| acceptance | Acceptance / Every R-item verified or dropped with a reason |

The Russian defaults live in `PHASE_NOTES` in `scripts/pilot.py`; override them with `--note-ru` / `--note-ru-sub`.

## Visual decisions (fixed by the mockup)

- Light theme by default; background `#f4f5f8`, white cards, 20 px radius, a thin border.
- The active-phase card is indigo `#2f49e0` with a large timer on the right and "in “<phase>”" under it.
- A progress bar of 8 segments: `done` — light indigo, `active` — an orange→yellow gradient, `ahead` — muted.
- Mode and depth chips are bordered pills; the logo is `ERP` + a black block `Pilot`.
- Typography: Inter (system fallback), a 32 px headline, 14 px table text, wrapping inside cells.
