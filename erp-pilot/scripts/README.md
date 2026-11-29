# `pilot.py` — run state

Python 3.10+ standard library only. Every command accepts `--dir <run folder>` (default: the current folder).

```bash
P="python3 <skill>/scripts/pilot.py --dir .pilot/2026-10-26-warehouse-filter"

$P init --title-en "Warehouse filter" --repo acme/erp --mode semi-automatic --depth normal
        # optional: --title-ru "Фильтр по складу" for the dashboard's RU switch
$P set --dashboard-url https://…  --constraint "PR-only" --constraint "migrations are applied by an administrator"
$P set --helper review=my-review-skill --helper tickets=my-tickets-skill   # roles: interview, tickets, review, diagnose, design

$P phase preflight done --auto-next           # close the phase (with the traceability check) and open the next one
$P phase requirements done; $P phase briefing start
$P phase briefing skip --auto-next            # allowed at light depth; only the active or the next phase
$P phase spec start --reopen                  # reopen a closed phase (logged)
$P phase plan done --force                    # close despite gaps — only on the user's word, logged

$P req add "The order list can be filtered by warehouse" --source "brief, paragraph 2" --kind functional   # → R-1
$P req note R-1 "User's answer: the default warehouse comes from the profile"
$P req set R-1 --spec S-1                     # → specified
$P ticket add "Warehouse filter in the order list" --req R-1 --acceptance "the filter is kept in the URL"  # → T-1, R-1 → planned
$P ticket set T-1 --status in_progress --url https://…/issues/12
$P ticket set T-1 --status review             # handed over for review
$P ticket set T-1 --status done               # R-1 → implemented once all live tickets are done
$P req set R-1 --status verified              # only with a spec and closed tickets
$P req set R-2 --status dropped --reason "dropped by the user on 26 Oct: not needed in this release"
$P req set R-2 --status open --reopen         # going back needs --reopen (the reason is cleared, a log entry is added)

$P check --phase plan                         # gaps for the phase; exit code 1 if there are any
$P check                                      # full traceability (acceptance)
$P render                                     # → .pilot/<run-id>/dashboard/index.html
$P status; $P req list; $P ticket list; $P log "a comment for the log"
```

## Guards built into the script

| What | Rule |
|---|---|
| Phase order | `start` only after the previous phase is `done`/`skipped`; one phase is active at a time; starting a closed phase again needs `--reopen` |
| Closing a phase | `done` runs the traceability check for that phase; with gaps it refuses (exit code 2). `--force` closes it and writes `FORCED …` to the log |
| Skipping a phase | `skip` — only the active or the next phase; `requirements` and `acceptance` cannot be skipped |
| `R-n` statuses | forward only: `open → specified → planned → implemented → verified`; `dropped` requires `--reason`; going back needs `--reopen` |
| `implemented`/`verified` | need a spec and a live ticket; `verified` — all tickets `done`/`dropped` |
| Tickets | cannot be created without `--req`; a status change recomputes the requirement status (all live tickets `done` → `implemented`, all `dropped` → back to `specified`) |
| Markdown artifacts | `check` looks for `\| R-n \|` in `requirements.md` (from the Requirements phase on) and in `acceptance.md` (at Acceptance), and for a heading `### S-n — R-n` in `spec.md` (from the Spec phase on) |
| `init` | fills `<run-id>` and the date into the templates; does not overwrite without `--force` |

What is checked in each phase — the table in `references/phases.md`. The whole rule set is covered by
`tests/test_pilot.py` in the skill's source repository.
