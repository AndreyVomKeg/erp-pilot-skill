# erp-pilot-skill — English edition

[![Skillverdict](https://app.skillverdict.dev/badge/github.com/AndreyVomKeg/erp-pilot-skill/erp-pilot.svg)](https://app.skillverdict.dev/github.com/AndreyVomKeg/erp-pilot-skill/erp-pilot)
[![KukiLab](https://kukilab.dev/badge/github.com/AndreyVomKeg/erp-pilot-skill/erp-pilot.svg)](https://kukilab.dev/?check=https%3A%2F%2Fgithub.com%2FAndreyVomKeg%2Ferp-pilot-skill%2Ftree%2FHEAD%2Ferp-pilot)
[![KukiLab Scanner](https://github.com/AndreyVomKeg/erp-pilot-skill/actions/workflows/kukilab-scan.yml/badge.svg)](https://github.com/AndreyVomKeg/erp-pilot-skill/actions/workflows/kukilab-scan.yml)
[![validate](https://github.com/AndreyVomKeg/erp-pilot-skill/actions/workflows/validate.yml/badge.svg?branch=english)](https://github.com/AndreyVomKeg/erp-pilot-skill/actions/workflows/validate.yml?query=branch%3Aenglish)
[![License: MIT](https://img.shields.io/github/license/AndreyVomKeg/erp-pilot-skill)](LICENSE)

> This branch (`english`) holds the English edition of the skill. The Russian original lives on
> [`main`](https://github.com/AndreyVomKeg/erp-pilot-skill/tree/main). The two branches are kept side by side and
> are not meant to be merged into each other.

The "ERP Pilot" agent skill takes a code change to an ERP, accounting or admin portal (any repository with a
database, access rights and a web client) from the brief to acceptance in eight phases — Preflight →
Requirements → Briefing → Spec → Plan → Development → Code review → Acceptance — with end-to-end traceability
"requirement → spec → ticket → acceptance", guarded gates and a live dashboard.

```
erp-pilot/                  # the skill itself (folder = name in SKILL.md)
  SKILL.md                  # hub: task sizing, modes, depth, the 8 steps, boundaries
  references/short-path.md  # short path for a small code fix: steps and stop conditions
  references/phases.md      # Preflight checklist, phase inputs/outputs, depth table, review checklist
  references/dashboard.md   # state.json schema, phase texts, publishing the dashboard
  scripts/pilot.py          # run-state CLI (stdlib) with guards; scripts/README.md — commands and rules
  templates/*.md            # requirements / spec / plan / acceptance
  assets/dashboard/         # dashboard template (EN/RU, light/dark theme)
examples/demo-run/          # sample run with filled-in artifacts and a rendered dashboard (still in Russian)
tests/test_pilot.py         # tests for the pilot.py guards (unittest, no dependencies)
```

![ERP Pilot dashboard](docs/dashboard-preview.png)

## What the script guarantees

- Phases open strictly in order; `phase <id> done` closes a phase only when the trace has no gaps
  (including the `| R-n |` rows in `requirements.md`/`acceptance.md` and the `### S-n — R-n` headings in `spec.md`).
- `requirements` and `acceptance` cannot be skipped; of the others, only the active or the next phase.
- Requirement statuses only move forward; `dropped` needs a reason; going back and closing with gaps are possible
  only with the explicit flags `--reopen` / `--force` and end up in the log and the report.
- A ticket cannot be created without a requirement; changing a ticket's status recalculates the requirement's status.

## Installation

```bash
cd erp-pilot-skill && zip -r erp-pilot.zip erp-pilot
```
Upload `erp-pilot.zip` where your agent platform takes skills (in Perplexity Computer: the Skills page, My Skills
or a project), or copy the `erp-pilot/` folder into the platform's skills directory. The skill needs Python 3.10+
and git in the agent's environment.

## Checks

```bash
python3 -m unittest discover -s tests -v                       # pilot.py guards
python3 erp-pilot/scripts/pilot.py --dir examples/demo-run status
python3 erp-pilot/scripts/pilot.py --dir examples/demo-run check --phase plan
python3 erp-pilot/scripts/pilot.py --dir examples/demo-run render --out /tmp/dashboard.html
agentskills validate erp-pilot/                                # if the Agent Skills validator is installed
```

CI (`.github/workflows/validate.yml`) runs the tests, a smoke run, the frontmatter check and the security scan on
every push and pull request.

## Project helper skills

ERP Pilot is not tied to any particular project. If the target project has its own skills for interviews/ADRs
(architecture decision records), ticket breakdown, code review, diagnosis or a design system, Preflight records
them by role (`pilot.py set --helper review=<name> …`) and they are used in the matching phases; otherwise the
built-in checklists from `references/phases.md` do the job.

## License

MIT — see [LICENSE](LICENSE).
