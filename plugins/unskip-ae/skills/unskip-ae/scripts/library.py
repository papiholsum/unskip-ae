"""Manage the reference library (references/reference-library): list it, add a newly studied edit.

    python3 library.py list
    python3 library.py index          # rewrite reference-library/INDEX.md from edits.tsv + report scorecards
    python3 library.py add --slug 14_NEWEVENT2026 --work WORKDIR/14_NEWEVENT2026 --reports REPORTSDIR \
        --title "New Event 2026 Aftermovie" --type aftermovie --short NewEv --brand "..." --frame "2.39 native" \
        --status FINAL --source "03_REF/New Event.mp4" --notes "what it's good for" [--comparison FILE.md ...] [--force]

`add` copies <work>/{shots.csv,loudness.csv,summary.txt,info.txt,transcript.txt,energy_chart.png} into data/<slug>/,
<reports>/<slug>.md and <slug>_shotlog.csv into reports/ and shotlogs/, validates the shot log, and writes the
edits.tsv row.  Then: run aggregate_house.py, update house-style.md and INDEX.md, and note it in CHANGELOG.md.
type is one of aftermovie | recognition | sales | story | spot (a new type is fine; it just forms its own group).
"""
import argparse, csv, datetime, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

LIB = _common.LIBRARY
COLS = ["slug", "short", "title", "type", "brand", "runtime_s", "frame", "status", "added", "source", "notes"]


def read():
    with open(os.path.join(LIB, "edits.tsv"), newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write(rows):
    with open(os.path.join(LIB, "edits.tsv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, delimiter="\t", lineterminator="\n"); w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})


def write_index(rows):
    import glob, scorecard
    def rt(x):
        try:
            v = float(x); return f"{int(v // 60)}:{int(round(v % 60)):02d}"
        except ValueError:
            return x
    order = ["aftermovie", "recognition", "sales", "story", "spot"]
    rows = sorted(rows, key=lambda r: (order.index(r["type"]) if r["type"] in order else 99, r["slug"]))
    out = ["# Reference library", "",
           f"{len(rows)} studied edits. `edits.tsv` is the source of truth; this file is rebuilt by `python3 scripts/library.py index`.",
           "House numbers come from `python3 scripts/aggregate_house.py` (the house group = type `aftermovie`).", "",
           "| Edit | Slug | Type | Runtime | Frame | Status | Playbook fit | Good for |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        rep = os.path.join(LIB, "reports", f"{r['slug']}.md"); t = scorecard.tally(rep) if os.path.exists(rep) else None
        fit = f"{t['fit']:.0f}%" if t else "n/a"
        out.append(f"| {r['title']} | `{r['slug']}` | {r['type']} | {rt(r['runtime_s'])} | {r['frame']} | {r['status']} | {fit} | {r['notes']} |")
    comps = sorted(os.path.basename(p) for p in glob.glob(os.path.join(LIB, "reports", "*comparison*.md")))
    out += ["", "Playbook fit = (YES + 0.5 x PARTIAL) / scored items on the playbook Section 11 scorecard, as judged in each report.", "",
            "## Files per edit", "",
            "- `reports/<slug>.md`: the 12-section analysis (identity, structure map, anchors, opening/closing, shot vocabulary, rhythm, "
            "sound, graphics, color, scorecard, steal/avoid, AE implications).",
            "- `shotlogs/<slug>_shotlog.csv`: one row per shot, vocabulary in `assets/vocab.json` (validate with `scripts/validate_shotlog.py`).",
            "- `data/<slug>/`: `shots.csv` (automatic cut list), `loudness.csv` (per-second loudness), `summary.txt` (pace and loudness stats), "
            "`transcript.txt`, `energy_chart.png`, `info.txt` (source file and format).", "",
            "## Comparisons", ""] + [f"- `reports/{c}`" for c in comps] + [""]
    p = os.path.join(LIB, "INDEX.md"); open(p, "w").write("\n".join(out)); return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list"); sub.add_parser("index")
    p = sub.add_parser("add")
    for k in ("slug", "work", "reports", "title", "type", "short"):
        p.add_argument("--" + k, required=True)
    for k in ("brand", "frame", "status", "source", "notes"):
        p.add_argument("--" + k, default="")
    p.add_argument("--comparison", nargs="*", default=[]); p.add_argument("--force", action="store_true")
    a = ap.parse_args()
    rows = read()
    if a.cmd == "list":
        for r in rows:
            print(f"{r['slug']:28s} {r['short']:7s} {r['type']:11s} {r['runtime_s']:>6s}s  {r['status'][:28]:28s} {r['title']}")
        return
    if a.cmd == "index":
        print(write_index(rows)); return
    if any(r["slug"] == a.slug for r in rows) and not a.force:
        raise SystemExit(f"{a.slug} already in the library (use --force to replace)")
    log = os.path.join(a.reports, f"{a.slug}_shotlog.csv"); rep = os.path.join(a.reports, f"{a.slug}.md")
    for f in (log, rep, os.path.join(a.work, "shots.csv"), os.path.join(a.work, "loudness.csv")):
        if not os.path.exists(f):
            raise SystemExit(f"missing {f}")
    v = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "validate_shotlog.py"), log,
                        "--shots", os.path.join(a.work, "shots.csv")])
    if v.returncode != 0 and not a.force:
        raise SystemExit("shot log failed validation (fix it, or --force to add anyway)")
    dd = os.path.join(LIB, "data", a.slug); os.makedirs(dd, exist_ok=True)
    for f in ("shots.csv", "loudness.csv", "summary.txt", "info.txt", "transcript.txt", "energy_chart.png"):
        if os.path.exists(os.path.join(a.work, f)):
            shutil.copy2(os.path.join(a.work, f), dd)
    shutil.copy2(rep, os.path.join(LIB, "reports")); shutil.copy2(log, os.path.join(LIB, "shotlogs"))
    for c in a.comparison:
        shutil.copy2(c, os.path.join(LIB, "reports"))
    runtime = ""
    for line in open(os.path.join(a.work, "info.txt")):
        if line.startswith("duration="):
            runtime = f"{float(line.split('=', 1)[1]):.1f}"
    row = {"slug": a.slug, "short": a.short, "title": a.title, "type": a.type, "brand": a.brand, "runtime_s": runtime,
           "frame": a.frame, "status": a.status, "added": datetime.date.today().isoformat(), "source": a.source, "notes": a.notes}
    rows = [r for r in rows if r["slug"] != a.slug] + [row]
    write(rows); write_index(rows)
    print(f"added {a.slug} ({a.type}); INDEX.md rebuilt. Next: aggregate_house.py, update house-style.md, CHANGELOG.md")


if __name__ == "__main__":
    main()
