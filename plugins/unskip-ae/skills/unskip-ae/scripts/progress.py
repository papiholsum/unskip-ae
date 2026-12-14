"""Live progress for long AE jobs, written to <dashboard>/status.json and rendered by the dashboard's index.html.

Tell it what happened (any number of processes; a file lock keeps concurrent writers safe):
  progress.py init   --job ID --title "Importing PROJECT-C" [--subtitle ...] [--unit files] [--total N]
  progress.py group  --job ID --name C50_001 [--detail "2026-10-03 PRE_EVENT · C50"] [--total 62] [--done 0] [--state queued]
  progress.py tick   --job ID [--name C50_001] (--add 1 | --done 62) [--state active] [--note "..."]
  progress.py log    --job ID "message"
  progress.py finish --job ID [--state done|error] [--note "..."]
  progress.py remove --job ID          |   progress.py show
Or let it watch files (best for agent fan-outs; each agent just writes its outputs):
  progress.py watch --job ID --spec spec.json [--interval 3] [--until-done]
  progress.py watch --job study --preset reference-study --work WORKDIR --reports REPORTSDIR [--until-done]
spec.json: {"title": "...", "unit": "...", "groups": [{"name": "...", "detail": "...",
            "total": 120 | {"lines": "path", "minus": 1} | {"glob": "pattern"},
            "done":  {"lines": "path", "minus": 1} | {"glob": "pattern"} | {"exists": "path", "min_bytes": 1},
            "complete_when": {"exists": "path", "min_bytes": 2000}, "note": {"glob": "pattern", "label": "frames"}}]}
States: queued, active, done, partial, skipped, error.  Dashboard dir: --dir, $UNSKIP_AE_DASHBOARD, or
$UNSKIP_AE_HOME/dashboard (default ~/.cache/unskip-ae/dashboard).  From Python: import progress; progress.tick(...).
"""
import argparse, fcntl, glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

LOG_KEEP = 80


def dash_dir(d=None):
    return d or os.environ.get("UNSKIP_AE_DASHBOARD") or os.path.join(_common.HOME, "dashboard")


def _update(fn, d=None):
    d = dash_dir(d); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, ".status.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        p = os.path.join(d, "status.json")
        try:
            data = json.load(open(p))
        except Exception:
            data = {}
        data.setdefault("jobs", {}); data.setdefault("order", [])
        fn(data)
        data["updated"] = time.time()
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, p)
        fcntl.flock(lk, fcntl.LOCK_UN)


def _job(data, job, create=True):
    j = data["jobs"].get(job)
    if j is None and create:
        j = data["jobs"][job] = {"id": job, "title": job, "subtitle": "", "unit": "items", "state": "running",
                                 "started": time.time(), "finished": None, "note": "", "total": 0, "done": 0,
                                 "groups": [], "log": []}
        data["order"] = [job] + [x for x in data["order"] if x != job]
    if j is not None:
        j["updated"] = time.time()
    return j


def _auto_state(g, explicit):
    if explicit:
        return explicit
    if g["total"] and g["done"] >= g["total"]:
        return "done"
    return "active" if g["done"] else g.get("state", "queued") if g.get("state") in ("queued", "skipped", "error") else "queued"


def init(job, title, subtitle="", unit="items", total=0, d=None):
    def f(data):
        data["jobs"].pop(job, None)
        j = _job(data, job); j.update(title=title, subtitle=subtitle, unit=unit, total=int(total or 0))
    _update(f, d)


def group(job, name, detail=None, total=None, done=None, state=None, note=None, d=None):
    def f(data):
        j = _job(data, job)
        g = next((x for x in j["groups"] if x["name"] == name), None)
        if g is None:
            g = {"name": name, "detail": "", "total": 0, "done": 0, "state": "queued", "note": ""}; j["groups"].append(g)
        if detail is not None: g["detail"] = detail
        if total is not None: g["total"] = int(total)
        if done is not None: g["done"] = int(done)
        if note is not None: g["note"] = note
        g["state"] = _auto_state(g, state); g["updated"] = time.time()
    _update(f, d)


def tick(job, name=None, add=None, done=None, state=None, note=None, d=None):
    def f(data):
        j = _job(data, job)
        tgt = j
        if name:
            tgt = next((x for x in j["groups"] if x["name"] == name), None)
            if tgt is None:
                tgt = {"name": name, "detail": "", "total": 0, "done": 0, "state": "queued", "note": ""}; j["groups"].append(tgt)
        if add is not None: tgt["done"] = int(tgt.get("done", 0)) + int(add)
        if done is not None: tgt["done"] = int(done)
        if note is not None: tgt["note"] = note
        if name:
            tgt["state"] = _auto_state(tgt, state); tgt["updated"] = time.time()
        elif state:
            j["state"] = state
    _update(f, d)


def log(job, msg, d=None):
    def f(data):
        j = _job(data, job); j["log"] = (j.get("log", []) + [[time.time(), str(msg)]])[-LOG_KEEP:]
    _update(f, d)


def finish(job, state="done", note=None, d=None):
    def f(data):
        j = _job(data, job); j["state"] = state; j["finished"] = time.time()
        if note is not None: j["note"] = note.replace(os.path.expanduser("~"), "~")
    _update(f, d)


def remove(job, d=None):
    def f(data):
        data["jobs"].pop(job, None); data["order"] = [x for x in data["order"] if x != job]
    _update(f, d)


def _count(spec):
    if spec is None:
        return None
    if isinstance(spec, (int, float)):
        return int(spec)
    if "lines" in spec:
        p = spec["lines"]
        n = sum(1 for _ in open(p, errors="ignore")) if os.path.exists(p) else 0
        return max(0, n - int(spec.get("minus", 0)))
    if "glob" in spec:
        return len(glob.glob(spec["glob"]))
    if "exists" in spec:
        p = spec["exists"]
        return 1 if os.path.exists(p) and os.path.getsize(p) >= int(spec.get("min_bytes", 1)) else 0
    return None


def preset_reference_study(work, reports):
    groups = []
    for sd in sorted(glob.glob(os.path.join(work, "*", "shots.csv"))):
        slug = os.path.basename(os.path.dirname(sd))
        groups.append({"name": slug, "detail": "reading sheets → logging shots → report",
                       "total": {"lines": sd, "minus": 1},
                       "done": {"lines": os.path.join(reports, f"{slug}_shotlog.csv"), "minus": 1},
                       "complete_when": {"exists": os.path.join(reports, f"{slug}.md"), "min_bytes": 2000},
                       "note": {"glob": os.path.join(work, f"tmp_{slug}", "*"), "label": "frames pulled"}})
    return {"title": "Reference study", "subtitle": f"{len(groups)} edits · shot logs + reports", "unit": "shots logged",
            "groups": groups}


def watch(job, spec, interval=3.0, until_done=False, d=None):
    init(job, spec.get("title", job), spec.get("subtitle", ""), spec.get("unit", "items"), d=d)
    while True:
        rows = []
        for gs in spec["groups"]:
            total = _count(gs.get("total")) or 0
            done = _count(gs.get("done")) or 0
            complete = bool(_count(gs.get("complete_when")))
            if complete:
                done = max(done, total); state = "done"
            else:
                done = min(done, total) if total else done
                state = "active" if done else "queued"
            note = ""
            if gs.get("note"):
                n = _count(gs["note"]); note = f"{n} {gs['note'].get('label', '')}".strip() if n else ""
            rows.append((gs["name"], gs.get("detail", ""), total, done, state, note))

        def f(data, rows=rows):
            j = _job(data, job)
            j["groups"] = [{"name": n, "detail": dt, "total": t, "done": dn, "state": s, "note": nt, "updated": time.time()}
                           for n, dt, t, dn, s, nt in rows]
        _update(f, d)
        if rows and all(r[4] == "done" for r in rows):
            if until_done:
                finish(job, "done", d=d); return
        time.sleep(interval)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    def common(p, job=True):
        p.add_argument("--dir")
        if job: p.add_argument("--job", required=True)
        return p
    p = common(sub.add_parser("init")); p.add_argument("--title", required=True); p.add_argument("--subtitle", default=""); p.add_argument("--unit", default="items"); p.add_argument("--total", type=int, default=0)
    p = common(sub.add_parser("group")); p.add_argument("--name", required=True); p.add_argument("--detail"); p.add_argument("--total", type=int); p.add_argument("--done", type=int); p.add_argument("--state"); p.add_argument("--note")
    p = common(sub.add_parser("tick")); p.add_argument("--name"); p.add_argument("--add", type=int); p.add_argument("--done", type=int); p.add_argument("--state"); p.add_argument("--note")
    p = common(sub.add_parser("log")); p.add_argument("message")
    p = common(sub.add_parser("finish")); p.add_argument("--state", default="done"); p.add_argument("--note")
    p = common(sub.add_parser("remove"))
    p = common(sub.add_parser("show"), job=False)
    p = common(sub.add_parser("watch")); p.add_argument("--spec"); p.add_argument("--preset", choices=["reference-study"]); p.add_argument("--work"); p.add_argument("--reports"); p.add_argument("--interval", type=float, default=3.0); p.add_argument("--until-done", action="store_true")
    a = ap.parse_args()
    if a.cmd == "init": init(a.job, a.title, a.subtitle, a.unit, a.total, a.dir)
    elif a.cmd == "group": group(a.job, a.name, a.detail, a.total, a.done, a.state, a.note, a.dir)
    elif a.cmd == "tick": tick(a.job, a.name, a.add, a.done, a.state, a.note, a.dir)
    elif a.cmd == "log": log(a.job, a.message, a.dir)
    elif a.cmd == "finish": finish(a.job, a.state, a.note, a.dir)
    elif a.cmd == "remove": remove(a.job, a.dir)
    elif a.cmd == "show":
        p = os.path.join(dash_dir(a.dir), "status.json")
        data = json.load(open(p)) if os.path.exists(p) else {"jobs": {}}
        for jid in data.get("order", []):
            j = data["jobs"][jid]; gs = j["groups"]
            t = sum(g["total"] for g in gs) if gs else j["total"]; dn = sum(g["done"] for g in gs) if gs else j["done"]
            print(f"{jid}: {j['state']} · {dn}/{t} {j['unit']} · {j['title']}")
    elif a.cmd == "watch":
        if a.preset == "reference-study":
            if not (a.work and a.reports): ap.error("--preset reference-study needs --work and --reports")
            spec = preset_reference_study(a.work, a.reports)
        elif a.spec:
            spec = json.load(open(a.spec))
        else:
            ap.error("watch needs --spec or --preset")
        watch(a.job, spec, a.interval, a.until_done, a.dir)


if __name__ == "__main__":
    main()
