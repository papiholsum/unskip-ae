#!/usr/bin/env python3
"""Pick the day's "best of the best" from scored selects (score_moments.py) using the house category mix.

  shortlist: python -I select_best.py shortlist --selects sel.csv --dir BESTOF --bank ref_bank.npz [--target 90] [--over 1.6]
             -> BESTOF/shortlist.txt (ids to refine)
  final:     python -I select_best.py final --selects sel.csv --dir BESTOF --bank ref_bank.npz [--target 90] [--hero 25]
             -> BESTOF/bestof.csv  (selects rows trimmed to their best window; t_in/t_out = window, orig_* kept)

Quotas follow the category mix of the reference aftermovies in the bank (shots per category).  ★★★ selects are
forced in unless soft.  final drops near-duplicate shots (peak-frame CLIP cosine > --dup) and re-tiers the stars:
the top --hero moments by score become ★★★ (marker Red), the rest ★★; the logger's rating stays in orig_rating."""
import argparse, csv, math, os, collections
import numpy as np

ORDER = ["EMOTIONAL", "PEOPLE", "PARTICIPATION", "MOVEMENT", "CINEMATIC", "ATMOSPHERE", "FILLER"]


def quotas(bank, target):
    meta = np.load(bank, allow_pickle=True)["meta"]
    c = collections.Counter(m[4] for m in meta if m[1] == "aftermovie" and m[4] in ORDER)
    tot = sum(c.values())
    q = {k: max(1, round(target * c[k] / tot)) for k in ORDER}
    return q, {k: c[k] / tot for k in ORDER}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["shortlist", "final"]); ap.add_argument("--selects", required=True)
    ap.add_argument("--dir", required=True); ap.add_argument("--bank", required=True)
    ap.add_argument("--target", type=int, default=90); ap.add_argument("--over", type=float, default=1.6)
    ap.add_argument("--hero", type=int, default=25); ap.add_argument("--dup", type=float, default=0.93)
    ap.add_argument("--soft", type=float, default=0.35)
    a = ap.parse_args()
    sel = {r["select_id"]: r for r in csv.DictReader(open(a.selects, newline=""))}
    src = "scan.csv" if a.mode == "shortlist" else "refine.csv"
    sc = list(csv.DictReader(open(os.path.join(a.dir, src))))
    q, mix = quotas(a.bank, a.target)
    ok = [s for s in sc if float(s["sharp_rel"]) >= a.soft or s["rating"] == "3"]
    bycat = collections.defaultdict(list)
    for s in ok:
        bycat[s["category"]].append(s)
    for c in bycat:
        bycat[c].sort(key=lambda s: -float(s["total"]))

    if a.mode == "shortlist":
        ids = []
        for c in ORDER:
            n = math.ceil(q[c] * a.over)
            hero = [s for s in bycat[c] if s["rating"] == "3"]
            rest = [s for s in bycat[c] if s["rating"] != "3"]
            ids += [s["select_id"] for s in hero] + [s["select_id"] for s in rest[:max(0, n - len(hero))]]
        open(os.path.join(a.dir, "shortlist.txt"), "w").write("\n".join(ids) + "\n")
        print(f"shortlist {len(ids)} of {len(sc)} (quotas {q}, x{a.over})")
        return

    z = np.load(os.path.join(a.dir, "refine_emb.npz")); emb = {k: z[k] for k in z.files}
    picked, vecs, drop_dup = [], [], []

    def try_add(s):
        v = emb.get(s["select_id"])
        if v is not None and vecs and max(float(v @ w) for w in vecs) > a.dup:
            drop_dup.append(s["select_id"]); return False
        picked.append(s)
        if v is not None:
            vecs.append(v)
        return True

    left = {}
    for c in ORDER:
        n = q[c]; got = 0
        for s in sorted(bycat[c], key=lambda s: (s["rating"] != "3", -float(s["total"]))):
            if got >= n and s["rating"] != "3":
                continue
            if try_add(s):
                got += 1
        left[c] = [s for s in bycat[c] if s not in picked and s["select_id"] not in drop_dup]
    # spill unused slots (a category that ran short) to the best leftovers anywhere
    spare = a.target - len(picked)
    pool = sorted((s for c in ORDER for s in left[c]), key=lambda s: -float(s["total"]))
    for s in pool:
        if spare <= 0:
            break
        if try_add(s):
            spare -= 1
    rank = sorted(picked, key=lambda s: -float(s["total"]))
    hero_ids = {s["select_id"] for s in rank[:a.hero]}
    out = []
    for i, s in enumerate(rank, 1):
        r = dict(sel[s["select_id"]])
        r["orig_t_in"], r["orig_t_out"], r["orig_rating"] = r["t_in"], r["t_out"], r["rating"]
        r["t_in"], r["t_out"] = s["win_t0"], s["win_t1"]
        r["rating"] = "3" if s["select_id"] in hero_ids else "2"
        r["total"] = s["total"]; r["rank"] = i
        near = s["near_ref"].split(" ")[0].split("_", 1)[-1]
        r["why"] = (f"best-of #{i}/{len(rank)} · score {float(s['total']):.2f} · aesthetic {float(s['aes_win']):.2f}"
                    f" · reads as {s['top_prompt'].replace('_', ' ')} · nearest ref {near} ({' '.join(s['near_ref'].split(' ')[1:])})"
                    f" · trimmed {float(r['orig_t_out']) - float(r['orig_t_in']):.1f}s → {float(s['win_t1']) - float(s['win_t0']):.1f}s")
        out.append(r)
    with open(os.path.join(a.dir, "bestof.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    cnt = collections.Counter(r["category"] for r in out)
    dur = sum(float(r["t_out"]) - float(r["t_in"]) for r in out)
    print(f"best-of {len(out)} moments, {dur / 60:.1f} min of picture; {len(drop_dup)} near-duplicates dropped")
    for c in ORDER:
        print(f"  {c:14s} {cnt[c]:3d}  (house {100 * mix[c]:.0f}% → quota {q[c]})")


if __name__ == "__main__":
    main()
