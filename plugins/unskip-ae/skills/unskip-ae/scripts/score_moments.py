#!/usr/bin/env python3
"""Score logged selects frame by frame and find each one's best moment window ("best of the best" pass).

  scan   (fast, keyframes only, every select):
    python -I score_moments.py scan   --selects sel.csv --inventory inv.csv --bank ref_bank.npz --out DIR [--min-rating 1]
  refine (dense 4 fps around the scan's best region, for the shortlisted ids):
    python -I score_moments.py refine --selects sel.csv --inventory inv.csv --bank ref_bank.npz --out DIR --ids ids.txt

Per frame: LAION aesthetic (house refs average ~4.85), house similarity (mean cosine to the 5 nearest reference shots),
signature-shot prompt scores (_vision.PROMPTS), sharpness; faces only with --faces (off by default); refine adds camera shake.
scan  -> DIR/scan.csv  (one row per select: scores, best window, nearest reference shot)
refine-> DIR/refine.csv (final window t0/t1 per select, plus per-window metrics).  Media read-only.
"""
import argparse, csv, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, _vision as V
try:
    import progress
except Exception:
    progress = None

# moment length targets by category (s): house ASL is ~1-1.5 s, so a select is the peak plus handles
WIN = {"EMOTIONAL": (3.0, 6.0), "CINEMATIC": (3.0, 5.0), "ATMOSPHERE": (3.0, 5.0), "MOVEMENT": (3.0, 5.0),
       "PEOPLE": (2.5, 4.0), "PARTICIPATION": (2.5, 4.0), "FILLER": (2.0, 3.0)}
USE_FACES = False   # off by default: every event has different people; score shot quality + house likeness only
FLAG_W = {"emotional-peak": 1.0, "tears": 1.2, "hug": 1.0, "ovation": 0.8, "ritual": 0.6, "spectacle": 0.6,
          "group-photo": 0.8, "host-moment": 0.6, "spot-select": 0.8, "graphic-plate": 0.5, "protagonist": 0.4}


def load(a):
    sel = list(csv.DictReader(open(a.selects, newline="")))
    inv = {r["clip"]: r for r in csv.DictReader(open(a.inventory, newline=""))}
    bank = np.load(a.bank, allow_pickle=True)
    return sel, inv, bank


def frame_feats(times, frames, bank, dense=False):
    emb, aes = V.embed(frames)
    sims = emb @ bank["emb"].T
    top = np.sort(sims, axis=1)[:, -5:]
    house = top.mean(1); near = sims.argmax(1)
    pr = V.prompt_scores(emb)
    fc = [V.faces(f) for f in frames] if USE_FACES else [(0, 0.0)] * len(frames); sh = [V.sharpness(f) for f in frames]
    shake = [0.0] + [V.shift(frames[i - 1], frames[i]) for i in range(1, len(frames))] if dense else [0.0] * len(frames)
    return dict(t=np.array(times), aes=aes, house=house, near=near, prompt=pr, nf=np.array([x[0] for x in fc]),
                face=np.array([x[1] for x in fc]), sharp=np.array(sh), shake=np.array(shake))


def frame_score(F, sharp_ref):
    # weights: picture quality and house likeness first, then signature-shot content, faces, focus gate
    s = (F["aes"] - 4.85) * 1.0 + (F["house"] - 0.72) * 12.0 + np.clip(F["prompt"].max(1), 0, None) * 25.0 \
        + (np.clip(F["face"] * 40, 0, 1.0) * 0.5 if USE_FACES else 0)
    soft = F["sharp"] < 0.35 * sharp_ref
    s = s - soft * 1.5 - np.clip(F["shake"] - 6, 0, None) * 0.15
    return s


def best_window(t, s, lo, hi, t_in, t_out):
    if len(t) == 0:
        return t_in, min(t_out, t_in + lo), 0.0
    best = (-1e9, t_in, t_in + lo)
    for L in np.arange(lo, hi + 0.01, 0.5):
        if L > (t_out - t_in):
            L = t_out - t_in
        for c in np.arange(t_in, t_out - L + 0.01, 0.25):
            m = (t >= c) & (t <= c + L)
            if not m.any():
                continue
            v = s[m].mean() + 0.04 * L          # tiny preference for a full moment over a sliver
            if v > best[0]:
                best = (v, c, c + L)
    return best[1], best[2], best[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["scan", "refine"]); ap.add_argument("--selects", required=True)
    ap.add_argument("--inventory", required=True); ap.add_argument("--bank", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--min-rating", type=int, default=1); ap.add_argument("--ids"); ap.add_argument("--job", default=None)
    ap.add_argument("--faces", action="store_true", help="add a small framing bonus for visible faces (off by default)")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    global USE_FACES; USE_FACES = a.faces
    sel, inv, bank = load(a)
    meta = bank["meta"]
    if a.mode == "refine":
        want = set(open(a.ids).read().split()); scan = {r["select_id"]: r for r in csv.DictReader(open(os.path.join(a.out, "scan.csv")))}
        sel = [r for r in sel if r["select_id"] in want]
    else:
        sel = [r for r in sel if int(r["rating"] or 1) >= a.min_rating]
    job = a.job or f"bestof-{a.mode}"
    if progress:
        progress.init(job, f"Best-of scoring · {a.mode}", f"{len(sel)} selects · CLIP aesthetic + house similarity + faces + focus", "selects", len(sel))
    # per-camera sharpness reference (median of medians) so a soft Insta clip isn't judged against Canon detail
    sharp_ref = {}
    rows, t0 = [], time.time()
    EMB = {}
    embp = os.path.join(a.out, "refine_emb.npz")
    if a.mode == "refine" and os.path.exists(embp):
        z = np.load(embp); EMB.update({k: z[k] for k in z.files})
    outname = "scan.csv" if a.mode == "scan" else "refine.csv"
    done_ids = set()
    if os.path.exists(os.path.join(a.out, outname)):
        prev = list(csv.DictReader(open(os.path.join(a.out, outname))))
        rows = prev; done_ids = {r["select_id"] for r in prev}
    for i, r in enumerate(sel):
        if r["select_id"] in done_ids:
            continue
        clip = inv.get(r["clip"]); path = clip["path"]; cam = r["camera"]
        ti, to = float(r["t_in"]), float(r["t_out"])
        if a.mode == "scan":
            times, frames = V.decode(path, ti, to - ti, keyframes=True)
            if len(frames) < 3:  # sparse keyframes (short selects / long GOP): fall back to 2 fps
                times, frames = V.decode(path, ti, to - ti, fps=2)
        else:
            sr = scan[r["select_id"]]; c0, c1 = float(sr["win_t0"]), float(sr["win_t1"])
            lo_t, hi_t = max(ti, c0 - 3), min(to, c1 + 3)
            times, frames = V.decode(path, lo_t, hi_t - lo_t, fps=4)
        if not frames:
            print("no frames", r["select_id"], flush=True); continue
        F = frame_feats(times, frames, bank, dense=(a.mode == "refine"))
        sharp_ref.setdefault(cam, []).append(float(np.median(F["sharp"])))
        sref = float(np.median(sharp_ref[cam]))
        s = frame_score(F, sref)
        lo, hi = WIN.get(r["category"], (2.5, 4.0))
        if a.mode == "scan":
            w0, w1, wv = best_window(F["t"], s, lo, hi, ti, to)
        else:
            w0, w1, wv = best_window(F["t"], s, lo, hi, max(ti, F["t"].min() - 0.25), min(to, F["t"].max() + 0.25))
        m = (F["t"] >= w0) & (F["t"] <= w1)
        if not m.any():
            m = np.ones(len(F["t"]), bool)
        pk = int(np.argmax(np.where(m, s, -1e9)))
        nr = meta[F["near"][pk]]
        top_prompt = list(V.PROMPTS)[int(F["prompt"][pk].argmax())]
        flags = [f for f in (r.get("flags") or "").split(";") if f]
        prior = {"3": 1.5, "2": 0.5, "1": 0.0}.get(r["rating"], 0) + sum(FLAG_W.get(f, 0) for f in flags)
        if a.mode == "refine":
            EMB[r["select_id"]] = V.embed([frames[pk]])[0][0]
        rows.append({
            "select_id": r["select_id"], "category": r["category"], "rating": r["rating"], "clip": r["clip"],
            "t_in": ti, "t_out": to, "win_t0": round(w0, 3), "win_t1": round(w1, 3), "peak_t": round(float(F["t"][pk]), 3),
            "win_score": round(float(wv), 3), "aes_win": round(float(F["aes"][m].mean()), 3), "aes_max": round(float(F["aes"].max()), 3),
            "house_win": round(float(F["house"][m].mean()), 4), "top_prompt": top_prompt,
            "prompt_val": round(float(F["prompt"][pk].max()), 4), "faces_max": int(F["nf"].max()),
            "face_area_max": round(float(F["face"].max()), 4), "sharp_rel": round(float(np.median(F["sharp"][m]) / max(sref, 1e-6)), 3),
            "shake_win": round(float(F["shake"][m].mean()), 2) if a.mode == "refine" else "",
            "prior": prior, "total": round(float(wv) + prior, 3), "frames": len(frames),
            "near_ref": f"{nr[0]}#{nr[2]} {nr[4]} {nr[5]} {nr[6]}", "near_ref_note": str(nr[8])[:120],
        })
        if (i + 1) % 10 == 0 or i + 1 == len(sel):
            with open(os.path.join(a.out, outname), "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
            if EMB:
                np.savez(embp, **EMB)
        if progress:
            el = time.time() - t0; n = len(rows) - len(done_ids)
            progress.tick(job, add=1, note=f"{r['select_id']} {r['category']} win {w1 - w0:.1f}s · {el / max(n, 1):.1f}s/select")
    with open(os.path.join(a.out, outname), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    if EMB:
        np.savez(embp, **EMB)
    if progress:
        progress.finish(job)
    print(f"{len(rows)} rows -> {os.path.join(a.out, outname)} in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
