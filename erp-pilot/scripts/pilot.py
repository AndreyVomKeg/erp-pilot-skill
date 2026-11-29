#!/usr/bin/env python3
"""ERP Pilot run state CLI (stdlib only).

State lives in <dir>/state.json. Every command rewrites the file atomically and
appends a log entry. Guards (see scripts/README.md):

* phases open strictly in order; `done` runs the traceability check of that phase;
* `requirements` and `acceptance` cannot be skipped; other phases only while active/next;
* requirement statuses move forward only (open -> specified -> planned -> implemented
  -> verified), `dropped` needs --reason, going back needs --reopen and is journaled;
* `check` also reads requirements.md / spec.md / acceptance.md for matching R-n / S-n rows.

Run `pilot.py -h`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

PHASES = [
    "preflight",
    "requirements",
    "briefing",
    "spec",
    "plan",
    "development",
    "code_review",
    "acceptance",
]
UNSKIPPABLE = {"requirements", "acceptance"}

PHASE_NOTES = {
    "preflight": {
        "ru": ["Настраиваю репозиторий и дашборд",
               "Дальше бриф станет требованиями, и ни одно не потеряется до конца."],
        "en": ["Setting up the repo and the dashboard",
               "Next, the brief becomes requirements, and none of them gets lost before the end."],
    },
    "requirements": {
        "ru": ["Превращаю бриф в нумерованные требования",
               "Каждое R-n получит источник и дойдёт до приёмки."],
        "en": ["Turning the brief into numbered requirements",
               "Every R-item gets a source and will reach acceptance."],
    },
    "briefing": {
        "ru": ["Уточняю неясные требования", "Вопросы привязаны к номерам R-n."],
        "en": ["Clarifying unclear requirements", "Questions are tied to R-numbers."],
    },
    "spec": {
        "ru": ["Пишу спецификацию", "У каждого требования появляется решение S-n."],
        "en": ["Writing the spec", "Every requirement gets a decision S-n."],
    },
    "plan": {
        "ru": ["Собираю план и тикеты", "Вертикальные T-n с зависимостями и критериями приёмки."],
        "en": ["Building the plan and tickets", "Vertical T-items with dependencies and acceptance criteria."],
    },
    "development": {
        "ru": ["Реализую тикеты", "Коммиты по T-n, один PR на прогон."],
        "en": ["Implementing tickets", "Commits per T-item, one PR per run."],
    },
    "code_review": {
        "ru": ["Ревью по двум осям", "Стандарты репозитория и соответствие спеке."],
        "en": ["Two-axis code review", "Repo standards and spec compliance."],
    },
    "acceptance": {
        "ru": ["Приёмка", "Каждое R-n проверено или снято с причиной."],
        "en": ["Acceptance", "Every R-item verified or dropped with a reason."],
    },
}

REQ_STATUSES = ["open", "specified", "planned", "implemented", "verified", "dropped"]
REQ_ORDER = {s: i for i, s in enumerate(REQ_STATUSES[:-1])}  # dropped is out of band
REQ_KINDS = ["functional", "data", "ui", "security", "ops", "proposed"]
TICKET_STATUSES = ["todo", "in_progress", "review", "done", "dropped"]
MODES = ["manual", "semi-automatic", "automatic"]
DEPTHS = ["light", "normal", "deep"]
HELPER_ROLES = ["interview", "tickets", "review", "diagnose", "design"]

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "dashboard" / "index.html"
ARTIFACTS = ("requirements.md", "spec.md", "plan.md", "acceptance.md")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def die(msg: str, code: int = 2) -> None:
    print(f"pilot: {msg}", file=sys.stderr)
    sys.exit(code)


class State:
    def __init__(self, path: Path):
        self.path = path
        if not path.exists():
            die(f"{path} not found; run `pilot.py --dir {path.parent} init` first")
        self.data = json.loads(path.read_text(encoding="utf-8"))

    def save(self) -> None:
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, self.path)

    def log(self, event: str, phase: str | None = None) -> None:
        phase = phase or self.active_phase_id() or ""
        self.data.setdefault("log", []).append({"at": now_iso(), "phase": phase, "event": event})

    def active_phase_id(self) -> str | None:
        for p in self.data["phases"]:
            if p["status"] == "active":
                return p["id"]
        return None

    def phase(self, pid: str) -> dict:
        for p in self.data["phases"]:
            if p["id"] == pid:
                return p
        die(f"unknown phase {pid}; valid: {', '.join(PHASES)}")

    def find(self, coll: str, iid: str) -> dict:
        for it in self.data[coll]:
            if it["id"] == iid:
                return it
        die(f"{iid} not found in {coll}")

    def next_id(self, coll: str, prefix: str) -> str:
        nums = [int(i["id"].split("-")[1]) for i in self.data[coll] if i["id"].startswith(prefix + "-")]
        return f"{prefix}-{(max(nums) + 1) if nums else 1}"

    def recompute_req(self, rid: str) -> None:
        """Derive implemented/planned from the live tickets of a requirement."""
        req = self.find("requirements", rid)
        if req["status"] in ("verified", "dropped"):
            return
        tickets = [self.find("tickets", t) for t in req["tickets"]]
        live = [t for t in tickets if t["status"] != "dropped"]
        if live and all(t["status"] == "done" for t in live):
            req["status"] = "implemented"
        elif live:
            if req["status"] in ("open", "specified", "implemented"):
                req["status"] = "planned"
        elif req["status"] in ("planned", "implemented"):
            # every ticket dropped -> requirement is back to specified (or open)
            req["status"] = "specified" if req["spec"] else "open"


# ---------- traceability ----------

def _artifact(d: Path, name: str) -> str | None:
    p = d / name
    return p.read_text(encoding="utf-8") if p.exists() else None


def traceability_problems(data: dict, phase: str = "acceptance", run_dir: Path | None = None) -> list[str]:
    """Return human-readable gaps for the given phase. Empty list == OK.

    Phase thresholds (cumulative): requirements -> every R-n has source;
    spec -> every live R-n has spec; plan -> every live R-n has a live ticket;
    development -> no ticket in todo/in_progress; code_review -> all tickets done|dropped;
    acceptance -> every R-n verified|dropped(with reason).
    Markdown artifacts (if present in run_dir) must mention the ids too.
    """
    rank = PHASES.index(phase)
    out: list[str] = []
    reqs = data["requirements"]
    tickets = {t["id"]: t for t in data["tickets"]}

    req_md = spec_md = acc_md = None
    if run_dir is not None:
        req_md = _artifact(run_dir, "requirements.md")
        spec_md = _artifact(run_dir, "spec.md")
        acc_md = _artifact(run_dir, "acceptance.md")

    if rank >= PHASES.index("requirements") and not reqs:
        out.append("no requirements recorded (req add)")

    for r in reqs:
        rid = r["id"]
        if r["status"] == "dropped":
            if not r.get("reason"):
                out.append(f"{rid} dropped without reason")
            continue
        if rank >= PHASES.index("requirements"):
            if not r.get("source"):
                out.append(f"{rid} has no source")
            if req_md is not None and not re.search(rf"^\|\s*{re.escape(rid)}\s*\|", req_md, re.M):
                out.append(f"{rid} has no row in requirements.md")
        if rank >= PHASES.index("spec"):
            if not r["spec"]:
                out.append(f"{rid} has no spec (S-n)")
            elif spec_md is not None and not re.search(
                    rf"^#{{2,4}}\s+{re.escape(r['spec'])}\b.*\b{re.escape(rid)}\b", spec_md, re.M):
                out.append(f"{rid}: spec.md has no heading '{r['spec']} — {rid}'")
        if rank >= PHASES.index("plan"):
            live = [t for t in r["tickets"] if tickets.get(t, {}).get("status") != "dropped"]
            if not live:
                out.append(f"{rid} has no live tickets")
        if rank >= PHASES.index("acceptance"):
            if r["status"] != "verified":
                out.append(f"{rid} is {r['status']}, expected verified or dropped")
            if acc_md is not None and not re.search(rf"^\|\s*{re.escape(rid)}\s*\|", acc_md, re.M):
                out.append(f"{rid} has no row in acceptance.md")

    if rank >= PHASES.index("plan"):
        for t in data["tickets"]:
            if not t["requirements"]:
                out.append(f"{t['id']} is not linked to any requirement")
    if rank >= PHASES.index("development"):
        for t in data["tickets"]:
            if t["status"] in ("todo", "in_progress"):
                out.append(f"{t['id']} is {t['status']}, expected review, done or dropped")
    if rank >= PHASES.index("code_review"):
        for t in data["tickets"]:
            if t["status"] not in ("done", "dropped"):
                out.append(f"{t['id']} is {t['status']}, expected done or dropped")
    return out


# ---------- commands ----------

def cmd_init(a: argparse.Namespace) -> None:
    if not (a.title_en or a.title_ru):
        die("init needs --title-en (or --title-ru)")
    d = Path(a.dir)
    path = d / "state.json"
    if path.exists() and not a.force:
        die(f"{path} exists; use --force to overwrite")
    d.mkdir(parents=True, exist_ok=True)
    run_id = a.id or d.name
    started = now_iso()
    data = {
        "schema": 1,
        "run": {
            "id": run_id,
            "title": {"ru": a.title_ru or a.title_en, "en": a.title_en or a.title_ru},
            "mode": a.mode,
            "depth": a.depth,
            "started_at": started,
            "finished_at": None,
            "repo": a.repo,
            "branch": a.branch or f"pilot/{run_id}",
            "pr_url": None,
            "dashboard_url": None,
            "constraints": [],
            "helpers": {},
        },
        "phases": [
            {"id": p, "status": "ahead", "started_at": None, "finished_at": None,
             "note": {"ru": PHASE_NOTES[p]["ru"], "en": PHASE_NOTES[p]["en"]}}
            for p in PHASES
        ],
        "requirements": [],
        "tickets": [],
        "log": [{"at": started, "phase": "preflight", "event": "run created"}],
    }
    data["phases"][0].update(status="active", started_at=started)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    today = date.today().isoformat()
    for name in ARTIFACTS:
        src = HERE.parent / "templates" / name
        dst = d / name
        if src.exists() and not dst.exists():
            text = src.read_text(encoding="utf-8").replace("<run-id>", run_id).replace("<date>", today).replace("<дата>", today)
            dst.write_text(text, encoding="utf-8")
    print(f"created {path}")


def cmd_set(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    run = s.data["run"]
    changed = []
    for key in ("dashboard_url", "pr_url", "repo", "branch", "mode", "depth"):
        val = getattr(a, key)
        if val is not None:
            run[key] = val
            changed.append(key)
    if a.title_ru:
        run["title"]["ru"] = a.title_ru
        changed.append("title.ru")
    if a.title_en:
        run["title"]["en"] = a.title_en
        changed.append("title.en")
    if a.constraint:
        run.setdefault("constraints", []).extend(a.constraint)
        changed.append("constraints")
    if a.helper:
        helpers = run.setdefault("helpers", {})
        for item in a.helper:
            if "=" not in item:
                die(f"--helper expects role=skill-name, got {item!r}")
            role, name = item.split("=", 1)
            if role not in HELPER_ROLES:
                die(f"unknown helper role {role!r}; valid: {', '.join(HELPER_ROLES)}")
            helpers[role] = name.strip() or None
        changed.append("helpers")
    if not changed:
        die("nothing to set")
    s.log("run updated: " + ", ".join(changed))
    s.save()
    print("ok: " + ", ".join(changed))


def _print_problems(label: str, problems: list[str]) -> None:
    print(f"{label}:", file=sys.stderr)
    for p in problems:
        print("  - " + p, file=sys.stderr)


def cmd_phase(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    p = s.phase(a.phase)
    idx = PHASES.index(a.phase)
    t = now_iso()
    active = s.active_phase_id()
    event = f"phase {a.phase} {a.action}"

    if a.action == "start":
        if idx > 0 and s.data["phases"][idx - 1]["status"] not in ("done", "skipped"):
            die(f"previous phase {PHASES[idx - 1]} is not done/skipped")
        if active and active != a.phase:
            die(f"phase {active} is still active; finish it first")
        if p["status"] in ("done", "skipped"):
            if not a.reopen:
                die(f"phase {a.phase} is already {p['status']}; use --reopen to open it again")
            p["finished_at"] = None
            event = f"phase {a.phase} reopened"
            if a.phase == "acceptance":
                s.data["run"]["finished_at"] = None
        p.update(status="active", started_at=p["started_at"] or t)

    elif a.action == "done":
        if p["status"] != "active":
            die(f"phase {a.phase} is not active")
        problems = traceability_problems(s.data, a.phase, Path(a.dir))
        if problems and not a.force:
            _print_problems(f"{a.phase} cannot close ({len(problems)} gap(s))", problems)
            print("pilot: fix the gaps or pass --force (journaled; needs the user's explicit word)",
                  file=sys.stderr)
            sys.exit(2)
        if problems:
            event += f" FORCED with {len(problems)} gap(s): " + "; ".join(problems)
        p.update(status="done", finished_at=t)
        if a.phase == "acceptance":
            s.data["run"]["finished_at"] = t

    elif a.action == "skip":
        if a.phase in UNSKIPPABLE:
            die(f"phase {a.phase} cannot be skipped")
        is_next = (active is None and (idx == 0 or s.data["phases"][idx - 1]["status"] in ("done", "skipped")))
        if p["status"] != "active" and not (p["status"] == "ahead" and is_next):
            die(f"phase {a.phase} is {p['status']}; only the active or the next phase can be skipped")
        p.update(status="skipped", started_at=p["started_at"] or t, finished_at=t)

    if a.action in ("done", "skip") and a.auto_next and idx + 1 < len(PHASES):
        nxt = s.data["phases"][idx + 1]
        nxt.update(status="active", started_at=t)
    if a.note_ru:
        p["note"]["ru"] = [a.note_ru, a.note_ru_sub or p["note"]["ru"][1]]
    if a.note_en:
        p["note"]["en"] = [a.note_en, a.note_en_sub or p["note"]["en"][1]]
    s.log(event, a.phase)
    s.save()
    print(f"ok: {a.phase} -> {p['status']}")


def _set_req_status(s: State, r: dict, new: str, a: argparse.Namespace) -> None:
    cur = r["status"]
    if new == cur:
        return
    if new == "dropped":
        if not (a.reason or r.get("reason")):
            die("dropped requires --reason")
        r["status"] = "dropped"
        return
    backwards = cur == "dropped" or REQ_ORDER[new] < REQ_ORDER[cur]
    if backwards:
        if not a.reopen:
            die(f"{r['id']}: {cur} -> {new} goes backwards; pass --reopen (journaled)")
        if cur == "dropped":
            r["reason"] = None
        s.log(f"{r['id']} reopened: {cur} -> {new}")
    if new in ("implemented", "verified"):
        if not r["spec"]:
            die(f"{r['id']}: cannot be {new} without a spec (S-n)")
        live = [t for t in r["tickets"] if s.find("tickets", t)["status"] != "dropped"]
        if not live:
            die(f"{r['id']}: cannot be {new} without a live ticket")
    if new == "verified" and any(s.find("tickets", t)["status"] not in ("done", "dropped") for t in r["tickets"]):
        die(f"{r['id']}: cannot be verified while a ticket is not done/dropped")
    r["status"] = new


def cmd_req(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    if a.req_cmd == "add":
        rid = s.next_id("requirements", "R")
        s.data["requirements"].append({
            "id": rid, "text": a.text, "source": a.source, "kind": a.kind,
            "status": "open", "spec": None, "tickets": [], "note": None, "reason": None,
        })
        s.log(f"{rid} added")
        print(rid)
    elif a.req_cmd == "set":
        r = s.find("requirements", a.id)
        if a.spec:
            r["spec"] = a.spec
            if r["status"] == "open":
                r["status"] = "specified"
        if a.ticket:
            for t in a.ticket:
                s.find("tickets", t)
                if t not in r["tickets"]:
                    r["tickets"].append(t)
            s.recompute_req(a.id)
        if a.text:
            r["text"] = a.text
        if a.reason:
            r["reason"] = a.reason
        if a.kind:
            r["kind"] = a.kind
        if a.status:
            _set_req_status(s, r, a.status, a)
        s.log(f"{a.id} updated -> {r['status']}")
        print(f"ok: {a.id} {r['status']}")
    elif a.req_cmd == "note":
        r = s.find("requirements", a.id)
        r["note"] = (r["note"] + "\n" if r["note"] else "") + a.text
        s.log(f"{a.id} note added")
        print("ok")
    elif a.req_cmd == "list":
        for r in s.data["requirements"]:
            print(f"{r['id']:5} {r['status']:12} {r['kind']:10} spec={r['spec'] or '-':5} "
                  f"tickets={','.join(r['tickets']) or '-'}  {r['text']}")
        return
    s.save()


def cmd_ticket(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    if a.ticket_cmd == "add":
        tid = s.next_id("tickets", "T")
        for r in a.req:
            s.find("requirements", r)
        for d in a.depends_on:
            s.find("tickets", d)
        s.data["tickets"].append({
            "id": tid, "title": a.title, "requirements": a.req, "depends_on": a.depends_on,
            "acceptance": a.acceptance, "status": "todo", "url": a.url,
        })
        for r in a.req:
            req = s.find("requirements", r)
            if tid not in req["tickets"]:
                req["tickets"].append(tid)
            s.recompute_req(r)
        s.log(f"{tid} added for {', '.join(a.req)}")
        print(tid)
    elif a.ticket_cmd == "set":
        t = s.find("tickets", a.id)
        if a.status:
            t["status"] = a.status
            for rid in t["requirements"]:
                s.recompute_req(rid)
        if a.url:
            t["url"] = a.url
        if a.title:
            t["title"] = a.title
        s.log(f"{a.id} -> {t['status']}")
        print(f"ok: {a.id} {t['status']}")
    elif a.ticket_cmd == "list":
        for t in s.data["tickets"]:
            print(f"{t['id']:5} {t['status']:12} req={','.join(t['requirements'])}  {t['title']}")
        return
    s.save()


def cmd_log(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    s.log(a.message)
    s.save()
    print("ok")


def cmd_check(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    phase = a.phase or s.active_phase_id() or "acceptance"
    problems = traceability_problems(s.data, phase, Path(a.dir))
    if problems:
        print(f"{len(problems)} problem(s) for phase {phase}:")
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print(f"ok: no traceability gaps for phase {phase}")


def cmd_render(a: argparse.Namespace) -> None:
    d = Path(a.dir)
    s = State(d / "state.json")
    tpl = Path(a.template) if a.template else TEMPLATE
    if not tpl.exists():
        die(f"template {tpl} not found")
    html = tpl.read_text(encoding="utf-8")
    if "__STATE__" not in html:
        die("template has no __STATE__ placeholder")
    payload = json.dumps(s.data, ensure_ascii=False).replace("</", "<\\/")
    out = Path(a.out) if a.out else d / "dashboard" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html.replace("__STATE__", payload), encoding="utf-8")
    print(f"rendered {out}")


def cmd_status(a: argparse.Namespace) -> None:
    s = State(Path(a.dir) / "state.json")
    run = s.data["run"]
    print(f"{run['id']}  mode={run['mode']} depth={run['depth']}  repo={run['repo']} branch={run['branch']}")
    for p in s.data["phases"]:
        mark = {"done": "✓", "active": "▶", "skipped": "–", "ahead": "·"}[p["status"]]
        print(f"  {mark} {p['id']:13} {p['status']}")
    rs = s.data["requirements"]
    ts = s.data["tickets"]
    helpers = ", ".join(f"{k}={v}" for k, v in (run.get("helpers") or {}).items() if v) or "-"
    print(f"requirements: {len(rs)}  tickets: {len(ts)}  dashboard: {run['dashboard_url'] or '-'}  helpers: {helpers}")


# ---------- parser ----------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="pilot.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=".", help="run directory containing state.json (default: .)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create a new run")
    p.add_argument("--id", help="run id (default: directory name)")
    p.add_argument("--title-en", help="run title (at least one of --title-en / --title-ru is required)")
    p.add_argument("--title-ru", help="optional Russian title for the dashboard's RU switch")
    p.add_argument("--mode", choices=MODES, default="semi-automatic")
    p.add_argument("--depth", choices=DEPTHS, default="normal")
    p.add_argument("--repo", required=True, help="owner/name of the target repository")
    p.add_argument("--branch")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("set", help="update run fields")
    for key in ("dashboard-url", "pr-url", "repo", "branch", "title-ru", "title-en"):
        p.add_argument("--" + key)
    p.add_argument("--mode", choices=MODES)
    p.add_argument("--depth", choices=DEPTHS)
    p.add_argument("--constraint", action="append", help="repeatable repository constraint")
    p.add_argument("--helper", action="append",
                   help=f"role=skill-name, repeatable; roles: {', '.join(HELPER_ROLES)}")
    p.set_defaults(fn=cmd_set)

    p = sub.add_parser("phase", help="start / done / skip a phase (guarded)")
    p.add_argument("phase", choices=PHASES)
    p.add_argument("action", choices=["start", "done", "skip"])
    p.add_argument("--auto-next", action="store_true", help="activate the next phase after done/skip")
    p.add_argument("--force", action="store_true", help="close despite traceability gaps (journaled)")
    p.add_argument("--reopen", action="store_true", help="start a phase that is already done/skipped")
    p.add_argument("--note-ru")
    p.add_argument("--note-ru-sub")
    p.add_argument("--note-en")
    p.add_argument("--note-en-sub")
    p.set_defaults(fn=cmd_phase)

    p = sub.add_parser("req", help="requirements")
    rs = p.add_subparsers(dest="req_cmd", required=True)
    q = rs.add_parser("add")
    q.add_argument("text")
    q.add_argument("--source", required=True, help="where in the brief this comes from")
    q.add_argument("--kind", choices=REQ_KINDS, default="functional")
    q = rs.add_parser("set")
    q.add_argument("id")
    q.add_argument("--status", choices=REQ_STATUSES)
    q.add_argument("--spec", help="S-n")
    q.add_argument("--ticket", action="append", help="T-n (repeatable)")
    q.add_argument("--text")
    q.add_argument("--kind", choices=REQ_KINDS)
    q.add_argument("--reason", help="required for --status dropped")
    q.add_argument("--reopen", action="store_true", help="allow a backwards status move (journaled)")
    q = rs.add_parser("note")
    q.add_argument("id")
    q.add_argument("text")
    rs.add_parser("list")
    p.set_defaults(fn=cmd_req)

    p = sub.add_parser("ticket", help="tickets")
    ts = p.add_subparsers(dest="ticket_cmd", required=True)
    q = ts.add_parser("add")
    q.add_argument("title")
    q.add_argument("--req", action="append", required=True, help="R-n (repeatable)")
    q.add_argument("--depends-on", action="append", default=[], help="T-n (repeatable)")
    q.add_argument("--acceptance", action="append", default=[], help="acceptance criterion (repeatable)")
    q.add_argument("--url")
    q = ts.add_parser("set")
    q.add_argument("id")
    q.add_argument("--status", choices=TICKET_STATUSES)
    q.add_argument("--url")
    q.add_argument("--title")
    ts.add_parser("list")
    p.set_defaults(fn=cmd_ticket)

    p = sub.add_parser("log", help="append a journal entry")
    p.add_argument("message")
    p.set_defaults(fn=cmd_log)

    p = sub.add_parser("check", help="traceability check (state + markdown artifacts); exit 1 on gaps")
    p.add_argument("--phase", choices=PHASES)
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("render", help="render dashboard HTML with embedded state")
    p.add_argument("--out")
    p.add_argument("--template")
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("status", help="print a short summary")
    p.set_defaults(fn=cmd_status)
    return ap


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.fn(args)
