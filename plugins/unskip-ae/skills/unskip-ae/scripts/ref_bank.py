#!/usr/bin/env python3
"""Build the house reference bank: CLIP embedding + aesthetic score of the middle frame of every logged reference shot.

    python -I ref_bank.py --out $UNSKIP_AE_HOME/models/ref_bank.npz      (unskip-ae venv; ~5-10 min)

Reads reference-library/edits.tsv (source paths under the project's drive root) and shotlogs/*.csv.  Skips BLACK/GRAPHIC
shots.  Saves emb (Nx768), aes, and per-shot meta (edit, type, shot, act, category, size, subject, dur, notes)."""
import argparse, csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, _vision as V

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "reference-library")


def tc(s):
    p = s.split(":"); return float(p[-1]) + 60 * float(p[-2]) + (3600 * float(p[-3]) if len(p) > 2 else 0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    ap.add_argument("--root", default="/Volumes/<DRIVE>/PROJECT-C")
    a = ap.parse_args()
    edits = {r["slug"]: r for r in csv.DictReader(open(os.path.join(LIB, "edits.tsv")), delimiter="\t")}
    E, A, META = [], [], []
    for f in sorted(os.listdir(os.path.join(LIB, "shotlogs"))):
        slug = f.replace("_shotlog.csv", ""); e = edits.get(slug)
        if not e:
            continue
        src = os.path.join(a.root, e["source"])
        if not os.path.exists(src):
            print("missing", src); continue
        shots = [r for r in csv.DictReader(open(os.path.join(LIB, "shotlogs", f))) if r["category"] not in ("BLACK", "GRAPHIC")]
        times, frames = V.decode(src, 0, float(e["runtime_s"]) + 2, fps=4, look=False)
        times = np.array(times); pick = []
        for r in shots:
            mid = tc(r["start_tc"]) + float(r["dur_s"]) / 2
            if len(times):
                pick.append(frames[int(np.argmin(np.abs(times - mid)))])
        emb, aes = V.embed(pick)
        E.append(emb); A.append(aes)
        for r in shots:
            META.append([slug, e["type"], r["shot"], r["act"], r["category"], r["size"], r["subject"], r["dur_s"], r["notes"][:200]])
        print(f"{slug}: {len(shots)} shots, mean aesthetic {aes.mean():.2f}", flush=True)
    np.savez_compressed(a.out, emb=np.concatenate(E), aes=np.concatenate(A), meta=np.array(META, dtype=object))
    print("bank:", sum(len(x) for x in A), "shots ->", a.out)


if __name__ == "__main__":
    main()
