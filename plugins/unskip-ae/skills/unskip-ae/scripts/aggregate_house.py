"""Recompute the house-style numbers from the reference library (shot logs + per-edit data + reports).

    python aggregate_house.py                      # whole library; 'house' = edits whose type is aftermovie
    python aggregate_house.py --house-type spot    # treat another type as the house group
    python aggregate_house.py --compare WORKDIR [--compare-shotlog CSV]   # put a cut (prepped + analyzed) next to the house curve

Library layout (references/reference-library): edits.tsv, shotlogs/<slug>_shotlog.csv, data/<slug>/{shots.csv,
loudness.csv,summary.txt}, reports/<slug>.md.  Means are equal-weight across edits (each edit counts once).
Decile curves use the automatic cut list (shots.csv) and per-second short-term loudness, relative to each edit's mean.
"""
import argparse, csv, collections, os, re, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common, scorecard

ACTS = ["DISRUPTION", "STRUGGLE", "SHIFT", "PROOF", "IDENTITY", "CTA", "OTHER"]
AB = {"DISRUPTION": "D", "STRUGGLE": "St", "SHIFT": "Sh", "PROOF": "P", "IDENTITY": "I", "CTA": "CTA", "OTHER": "O"}
CATS = ["EMOTIONAL", "MOVEMENT", "PARTICIPATION", "CINEMATIC", "ATMOSPHERE", "PEOPLE", "FILLER", "GRAPHIC", "BLACK"]
TARGET = {"DISRUPTION": "10-15", "STRUGGLE": "15-25", "SHIFT": "15-20", "PROOF": "25-35", "IDENTITY": "15-20"}
MIXES = [("category", CATS), ("size", ["EWS", "WS", "MS", "MCU", "CU", "ECU", "N/A"]),
         ("camera", ["tripod", "handheld", "gimbal", "drone", "slider-dolly", "phone", "unknown", "screen-capture"]),
         ("motion", ["static", "pan", "push-in", "track/follow", "tilt", "pull-out", "whip", "reveal", "orbit"])]


def read_edits(lib):
    with open(os.path.join(lib, "edits.tsv"), newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def load_log(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["d"] = float(r["dur_s"])
    return rows


def share(rows, key, filt=None):
    c = collections.Counter(); tot = 0.0
    for r in rows:
        if filt and not filt(r):
            continue
        c[r[key].strip()] += r["d"]; tot += r["d"]
    return {k: 100 * v / tot for k, v in c.items()} if tot else {}


def seq(rows):
    out = []
    for r in rows:
        a = r["act"].strip()
        if a == "OTHER":
            continue
        if not out or out[-1][0] != a:
            out.append([a, r["d"]])
        else:
            out[-1][1] += r["d"]
    merged = []
    for a, d in out:                      # drop excursions shorter than 3 s for readability
        if d < 3.0 and merged:
            merged[-1][1] += d; continue
        if merged and merged[-1][0] == a:
            merged[-1][1] += d
        else:
            merged.append([a, d])
    return " > ".join(AB.get(a, a) for a, _ in merged)


def deciles(data_dir):
    """(ASL by decile from shots.csv, mean short-term LUFS by decile from loudness.csv)."""
    starts = []; dur = None
    with open(os.path.join(data_dir, "shots.csv")) as fh:
        for r in csv.DictReader(fh):
            starts.append(float(r["start_s"])); dur = float(r["end_s"])
    stl = []
    for line in open(os.path.join(data_dir, "loudness.csv")):
        if line[0].isdigit():
            stl.append(float(line.strip().split(",")[2]))
    asl, loud = [], []
    for k in range(10):
        a, b = dur * k / 10, dur * (k + 1) / 10
        n = sum(1 for s in starts if a <= s < b)
        asl.append((b - a) / max(1, n))
        seg = stl[int(a):max(int(a) + 1, int(b))]
        loud.append(sum(seg) / len(seg) if seg else -60.0)
    return asl, loud


def summary_fields(data_dir):
    p = os.path.join(data_dir, "summary.txt"); out = {}
    if not os.path.exists(p):
        return out
    t = open(p).read()
    m = re.search(r"runtime: \S+ \(([\d.]+)s\)", t); out["runtime"] = float(m.group(1)) if m else None
    m = re.search(r"shots detected: (\d+)\s+ASL: ([\d.]+)s", t); out["auto_shots"], out["auto_asl"] = (int(m.group(1)), float(m.group(2))) if m else (None, None)
    m = re.search(r"integrated (-?[\d.]+) LUFS, LRA ([\d.]+)", t); out["lufs"], out["lra"] = (float(m.group(1)), float(m.group(2))) if m else (None, None)
    m = re.search(r"= (\d+)% of runtime", t); out["speech"] = int(m.group(1)) if m else None
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--library", default=_common.LIBRARY)
    ap.add_argument("--house-type", default="aftermovie")
    ap.add_argument("--compare", help="workdir of a prepped+analyzed cut to put next to the house curve")
    ap.add_argument("--compare-shotlog", help="shot log CSV for the compared cut (enables act shares)")
    a = ap.parse_args()
    lib = a.library; edits = read_edits(lib)
    short = {e["slug"]: e["short"] for e in edits}
    data = {e["slug"]: load_log(os.path.join(lib, "shotlogs", e["slug"] + "_shotlog.csv")) for e in edits}
    house = [e["slug"] for e in edits if e["type"] == a.house_type]
    if not house:
        raise SystemExit(f"no edits of type {a.house_type!r} in the library")
    P = print
    P(f"Library: {len(edits)} edits · house group = type '{a.house_type}': {', '.join(short[s] for s in house)}\n")
    P("== Per-edit basics (auto measurements from summary.txt; reports carry corrected counts) ==")
    P(f"{'edit':8s} {'type':11s} {'runtime':>7s} {'logged':>6s} {'ASL(log)':>8s} {'speech%':>7s} {'LUFS':>6s} {'LRA':>5s}")
    for e in edits:
        s = e["slug"]; sf = summary_fields(os.path.join(lib, "data", s)); rt = sum(r["d"] for r in data[s])
        P(f"{short[s]:8s} {e['type']:11s} {rt:7.1f} {len(data[s]):6d} {rt / len(data[s]):8.2f} {str(sf.get('speech', '')):>7s} {str(sf.get('lufs', '')):>6s} {str(sf.get('lra', '')):>5s}")
    P()
    P("== Act share of runtime (% by duration) ==")
    P(f"{'edit':8s}" + "".join(f"{AB[x]:>6s}" for x in ACTS) + "   act order (runs >=3 s)")
    for e in edits:
        sh = share(data[e["slug"]], "act")
        P(f"{short[e['slug']]:8s}" + "".join(f"{sh.get(x, 0):6.1f}" for x in ACTS) + "   " + seq(data[e["slug"]]))
    P(f"{'HOUSE':8s}" + "".join(f"{st.mean(share(data[s], 'act').get(x, 0) for s in house):6.1f}" for x in ACTS))
    P(f"{'target':8s}" + "".join(f"{TARGET.get(x, '-'):>6s}" for x in ACTS))
    P()
    P(f"== Footage category by act, house mean of per-edit % of act runtime ==")
    P(f"{'act':11s}" + "".join(f"{c[:5]:>7s}" for c in CATS))
    for x in ACTS[:5]:
        vals = [st.mean(share(data[s], "category", lambda r, x=x: r["act"].strip() == x).get(c, 0) for s in house) for c in CATS]
        P(f"{x:11s}" + "".join(f"{v:7.1f}" for v in vals))
    P()
    for key, order in MIXES:
        P(f"== {key} mix (% of runtime) ==")
        P(f"{'edit':8s}" + "".join(f"{o[:7]:>8s}" for o in order))
        for e in edits:
            sh = share(data[e["slug"]], key)
            P(f"{short[e['slug']]:8s}" + "".join(f"{sh.get(o, 0):8.1f}" for o in order))
        P(f"{'HOUSE':8s}" + "".join(f"{st.mean(share(data[s], key).get(o, 0) for s in house):8.1f}" for o in order))
        P()
    P("== subject mix, house mean (% runtime) ==")
    subs = collections.Counter()
    for s in house:
        for k, v in share(data[s], "subject").items():
            subs[k] += v / len(house)
    P(", ".join(f"{k} {v:.1f}" for k, v in subs.most_common()))
    P()
    P("== shot length by act, house (seconds, BLACK excluded) ==")
    for x in ACTS[:5]:
        ds = [r["d"] for s in house for r in data[s] if r["act"].strip() == x and r["category"].strip() != "BLACK"]
        if ds:
            P(f"{x:11s} median {st.median(ds):.2f}  mean {st.mean(ds):.2f}  n={len(ds)}")
    P()
    P("== Pace and loudness by tenth of runtime ==")
    dec = {s: deciles(os.path.join(lib, "data", s)) for s in house}
    P("decile        " + " ".join(f"{k + 1:>5d}" for k in range(10)))
    hasl = [st.mean(dec[s][0][k] for s in house) for k in range(10)]
    hloud = [st.mean(dec[s][1][k] - st.mean(dec[s][1]) for s in house) for k in range(10)]
    P("HOUSE ASL s   " + " ".join(f"{v:5.2f}" for v in hasl))
    P("HOUSE LU rel  " + " ".join(f"{v:+5.1f}" for v in hloud))
    for s in house:
        P(f"  {short[s]:6s} ASL  " + " ".join(f"{v:5.2f}" for v in dec[s][0]))
    if a.compare:
        casl, cloud = deciles(a.compare); m = st.mean(cloud)
        P(f"CUT ASL s     " + " ".join(f"{v:5.2f}" for v in casl))
        P(f"CUT LU rel    " + " ".join(f"{v - m:+5.1f}" for v in cloud))
        if a.compare_shotlog:
            rows = load_log(a.compare_shotlog); sh = share(rows, "act")
            P("CUT act share " + "  ".join(f"{AB[x]} {sh.get(x, 0):.1f}" for x in ACTS) + "   order: " + seq(rows))
    P()
    P("== Playbook scorecard (from each report's section 9) ==")
    for e in edits:
        t = scorecard.tally(os.path.join(lib, "reports", e["slug"] + ".md"))
        if t:
            c = t["counts"]
            P(f"{short[e['slug']]:8s} YES {c['YES']:2d}  PARTIAL {c['PARTIAL']:2d}  NO {c['NO']:2d}  N/A {c['N/A']:2d}  fit {t['fit']:3.0f}%")


if __name__ == "__main__":
    main()
