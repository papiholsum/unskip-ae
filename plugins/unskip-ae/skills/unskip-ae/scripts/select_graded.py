#!/usr/bin/env python3
"""Best-of from VISUAL grades (grade_brief.md) instead of model scores: the fix for "only hugs / shots not actually good".

  python -I select_graded.py --selects SEL.csv --scan BEST/scan.csv --grades 'BEST/review_sheets/grades_*.csv' \
      --out BEST/bestof.csv [--target 75] [--host-cap 6] [--per-setup 1] [--slices 10]

Rules:
- C never goes in.
- A first, then B to fill.
- One shot per `setup` (the grader's scene key).
- At most --host-cap host/stage-speaker shots.
- Every chronological slice of the day that has A/B shots is represented before any slice gets a second round.
- The window is centred on the grader's best frame: 1 = 15% in, 2 = the model's window, 3 = 85% in.
- Output: rating 3 = A, 2 = B.  Rows are in day order, and `rank` is chronological."""
import argparse, csv, glob, collections

LEN = {"EMOTIONAL": 4.0, "CINEMATIC": 4.0, "ATMOSPHERE": 4.0, "MOVEMENT": 4.0, "PEOPLE": 3.0, "PARTICIPATION": 3.0, "FILLER": 2.5}


def main():
    ap = argparse.ArgumentParser()
    for k in ("--selects", "--scan", "--grades", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--target", type=int, default=75); ap.add_argument("--host-cap", type=int, default=6)
    ap.add_argument("--per-setup", type=int, default=1); ap.add_argument("--slices", type=int, default=10)
    a = ap.parse_args()
    sel = list(csv.DictReader(open(a.selects, newline="")))
    pos = {r["select_id"]: i for i, r in enumerate(sel)}          # selects are in day (timeline) order
    byid = {r["select_id"]: r for r in sel}
    scan = {r["select_id"]: r for r in csv.DictReader(open(a.scan))}
    G = {}
    for f in sorted(glob.glob(a.grades)):
        for r in csv.DictReader(open(f, newline="")):
            sid = (r.get("select_id") or "").strip()
            if sid in byid and (r.get("grade") or "").strip().upper() in "ABC":
                G[sid] = {k: (v or "").strip() for k, v in r.items()}
    missing = [s for s in byid if s not in G]
    cand = [s for s in G if G[s]["grade"].upper() in ("A", "B")]
    sl = lambda s: pos[s] * a.slices // len(sel)
    host = lambda s: ("host" in G[s]["setup"].lower() or "speaker" in G[s]["setup"].lower()
                      or byid[s]["subject"] == "stage-speaker")
    picked, setups, nhost = [], collections.Counter(), 0

    def ok(s):
        return setups[G[s]["setup"].lower()] < a.per_setup and (not host(s) or nhost < a.host_cap)

    def add(s):
        nonlocal nhost
        picked.append(s); setups[G[s]["setup"].lower()] += 1; nhost += host(s)

    prior = lambda s: (-int(byid[s]["rating"] or 1), -float(scan.get(s, {}).get("total") or 0))
    for grade in ("A", "B"):
        pool = {i: sorted([s for s in cand if G[s]["grade"].upper() == grade and sl(s) == i], key=prior) for i in range(a.slices)}
        # round-robin over day slices so no part of the day is skipped
        while len(picked) < a.target and any(pool.values()):
            for i in range(a.slices):
                while pool[i]:
                    s = pool[i].pop(0)
                    if s not in picked and ok(s):
                        add(s); break
                if len(picked) >= a.target:
                    break
            if grade == "A" and len(picked) >= a.target:
                break
    picked.sort(key=lambda s: pos[s])
    out = []
    for n, s in enumerate(picked, 1):
        r = dict(byid[s]); g = G[s]; ti, to = float(r["t_in"]), float(r["t_out"])
        bf = g.get("best_frame", "2")
        c = ti + 0.15 * (to - ti) if bf == "1" else ti + 0.85 * (to - ti) if bf == "3" else \
            (float(scan[s]["win_t0"]) + float(scan[s]["win_t1"])) / 2 if s in scan else (ti + to) / 2
        L = min(LEN.get(r["category"], 3.0), to - ti)
        t0 = min(max(ti, c - L / 2), to - L)
        r["orig_t_in"], r["orig_t_out"], r["orig_rating"] = r["t_in"], r["t_out"], r["rating"]
        r["t_in"], r["t_out"] = f"{t0:.3f}", f"{t0 + L:.3f}"
        r["rating"] = "3" if g["grade"].upper() == "A" else "2"
        r["rank"] = n; r["total"] = 2 if r["rating"] == "3" else 1
        r["why"] = f"grade {g['grade'].upper()} · {g.get('what', '')} · setup {g.get('setup', '')} · day order #{n}"
        out.append(r)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    gc = collections.Counter(G[s]["grade"].upper() for s in G)
    print(f"graded {len(G)}/{len(byid)} (missing {len(missing)}) · A {gc['A']} B {gc['B']} C {gc['C']}")
    print(f"picked {len(out)}: A {sum(r['rating'] == '3' for r in out)} · host/stage {nhost} · "
          f"{sum(float(r['t_out']) - float(r['t_in']) for r in out) / 60:.1f} min")
    print("by category:", dict(collections.Counter(r["category"] for r in out)))
    print("by day slice:", [sum(1 for s in picked if sl(s) == i) for i in range(a.slices)])


if __name__ == "__main__":
    main()
