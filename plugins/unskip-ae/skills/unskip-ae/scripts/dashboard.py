"""Local AE dashboard on 127.0.0.1: live job progress + the reference study viewer.

  dashboard.py start [--dir D] [--port 8765] [--no-open]   start (or reuse) the server, open the page, print the URL
  dashboard.py stop  [--dir D]
  dashboard.py url   [--dir D]
  dashboard.py add-doc --group "PROJECT-C" --title "Anchor shortlist" --file PATH.md [--chart PNG] [--dir D]
  dashboard.py docs  [--dir D]                              rebuild docs.json (library + added docs)

Pages: index.html (jobs from status.json, refreshed every 2 s; written by progress.py) and study.html (house style,
playbook, learnings, every reference report with its pace/loudness chart, comparisons, and any added docs).
The page files are re-copied from the skill on every start, so improvements to the skill show up immediately.
Dashboard dir: --dir, $UNSKIP_AE_DASHBOARD, or ~/.cache/unskip-ae/dashboard.  Binds to 127.0.0.1 only.
"""
import argparse, csv, glob, json, os, shutil, socket, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common, progress

TYPE_LABEL = {"aftermovie": "Aftermovies", "recognition": "Recognition", "sales": "Sales & reflection",
              "story": "Story pieces", "spot": "Spots"}


def _link(src, dst):
    if os.path.islink(dst) or os.path.exists(dst):
        if os.path.islink(dst) and os.readlink(dst) == src:
            return
        if os.path.islink(dst) or os.path.isfile(dst):
            os.remove(dst)
        else:
            shutil.rmtree(dst)
    os.symlink(src, dst)


def build_docs(d):
    docs = [{"g": "Start here", "t": "House style (measured)", "f": "skilldocs/house-style.md"},
            {"g": "Start here", "t": "Aftermovie Playbook v2", "f": "skilldocs/playbook.md"},
            {"g": "Start here", "t": "AE prep workflow", "f": "skilldocs/ae-prep.md"},
            {"g": "Start here", "t": "Learnings log", "f": "skilldocs/learnings.md"},
            {"g": "Start here", "t": "Reference library index", "f": "library/INDEX.md"}]
    with open(os.path.join(_common.LIBRARY, "edits.tsv"), newline="") as fh:
        edits = list(csv.DictReader(fh, delimiter="\t"))
    order = ["aftermovie", "recognition", "sales", "story", "spot"]
    for t in order + sorted({e["type"] for e in edits} - set(order)):
        for e in edits:
            if e["type"] == t:
                docs.append({"g": TYPE_LABEL.get(t, t.title()), "t": e["title"], "f": f"library/reports/{e['slug']}.md",
                             "c": f"library/data/{e['slug']}/energy_chart.png"})
    short = {e["slug"]: e["short"] for e in edits}
    for p in sorted(glob.glob(os.path.join(_common.LIBRARY, "reports", "*comparison*.md"))):
        b = os.path.basename(p)[: -len("_comparison.md")]
        docs.append({"g": "Comparisons", "t": " vs ".join(short.get(x, x) for x in b.split("+")), "f": f"library/reports/{os.path.basename(p)}"})
    extra = os.path.join(d, "extra_docs.json")
    if os.path.exists(extra):
        docs += json.load(open(extra))
    with open(os.path.join(d, "docs.json"), "w") as fh:
        json.dump(docs, fh, indent=1)
    return docs


def prepare(d):
    os.makedirs(d, exist_ok=True)
    src = os.path.join(_common.ASSETS, "dashboard")
    for f in os.listdir(src):
        shutil.copy2(os.path.join(src, f), os.path.join(d, f))
    _link(_common.LIBRARY, os.path.join(d, "library"))
    _link(os.path.join(_common.SKILL, "references"), os.path.join(d, "skilldocs"))
    if not os.path.exists(os.path.join(d, "status.json")):
        progress._update(lambda data: None, d)
    build_docs(d)


def _alive(url):
    try:
        with urllib.request.urlopen(url + "index.html", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def _free_port(start):
    for p in range(start, start + 30):
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)   # same as http.server, so TIME_WAIT doesn't count as busy
            try:
                s.bind(("127.0.0.1", p)); return p
            except OSError:
                continue
    raise SystemExit("no free port")


def open_page(page):
    """Open a dashboard page in the editor's browser: $UNSKIP_AE_BROWSER (an app name, e.g. "Orca"), default Orca when
    installed, else the system default.  Set UNSKIP_AE_BROWSER=default to always use the system default browser."""
    app = os.environ.get("UNSKIP_AE_BROWSER", "Orca")
    if app and app != "default" and any(os.path.exists(os.path.join(r, app + ".app"))
                                         for r in ("/Applications", os.path.expanduser("~/Applications"))):
        if subprocess.run(["open", "-a", app, page], check=False).returncode == 0:
            return
    subprocess.run(["open", page], check=False)


def start(d, port=8765, open_browser=True):
    prepare(d)
    uf = os.path.join(d, "url.txt")
    url = open(uf).read().strip() if os.path.exists(uf) else ""
    if not (url and _alive(url)):
        port = _free_port(port)
        log = open(os.path.join(d, "server.log"), "a")
        proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", d],
                                stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
        open(os.path.join(d, "server.pid"), "w").write(str(proc.pid))
        url = f"http://127.0.0.1:{port}/"
        open(uf, "w").write(url)
        for _ in range(40):
            if _alive(url):
                break
            time.sleep(0.15)
    if open_browser:
        open_page(url + "index.html")
    print(url + "index.html")
    return url


def stop(d):
    pf = os.path.join(d, "server.pid")
    if os.path.exists(pf):
        pid = int(open(pf).read().strip() or 0)
        try:
            os.kill(pid, 15); print(f"stopped server {pid}")
        except ProcessLookupError:
            print("server was not running")
        os.remove(pf)
    for f in ("url.txt",):
        p = os.path.join(d, f)
        if os.path.exists(p):
            os.remove(p)


def add_doc(d, group, title, file, chart=None):
    os.makedirs(os.path.join(d, "extra"), exist_ok=True)
    name = f"{abs(hash(os.path.abspath(file))) % 10**8}_{os.path.basename(file)}"
    _link(os.path.abspath(file), os.path.join(d, "extra", name))
    entry = {"g": group, "t": title, "f": f"extra/{name}"}
    if chart:
        cname = f"{abs(hash(os.path.abspath(chart))) % 10**8}_{os.path.basename(chart)}"
        _link(os.path.abspath(chart), os.path.join(d, "extra", cname)); entry["c"] = f"extra/{cname}"
    ef = os.path.join(d, "extra_docs.json")
    extra = json.load(open(ef)) if os.path.exists(ef) else []
    extra = [e for e in extra if e["f"] != entry["f"]] + [entry]
    json.dump(extra, open(ef, "w"), indent=1)
    build_docs(d)
    print(f"added: {group} / {title}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("start", "stop", "url", "docs", "add-doc"):
        p = sub.add_parser(n); p.add_argument("--dir")
        if n == "start":
            p.add_argument("--port", type=int, default=8765); p.add_argument("--no-open", action="store_true")
        if n == "add-doc":
            p.add_argument("--group", required=True); p.add_argument("--title", required=True); p.add_argument("--file", required=True); p.add_argument("--chart")
    a = ap.parse_args(); d = progress.dash_dir(a.dir)
    if a.cmd == "start": start(d, a.port, not a.no_open)
    elif a.cmd == "stop": stop(d)
    elif a.cmd == "url":
        uf = os.path.join(d, "url.txt"); print((open(uf).read().strip() + "index.html") if os.path.exists(uf) else "not running")
    elif a.cmd == "docs": prepare(d); print(f"{len(build_docs(d))} docs")
    elif a.cmd == "add-doc": prepare(d); add_doc(d, a.group, a.title, a.file, a.chart)


if __name__ == "__main__":
    main()
