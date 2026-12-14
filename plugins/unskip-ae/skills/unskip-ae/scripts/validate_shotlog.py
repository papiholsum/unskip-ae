"""Check a shot log against the controlled vocabulary (assets/vocab.json) and its own timing.

    python3 validate_shotlog.py <shotlog.csv> [--shots shots.csv] [--runtime SECONDS]

Errors (exit 1): wrong header, values outside the vocab for act/category/size/subject/camera/motion, durations that
don't add up to the runtime (±1 s), detected shots missing from the log.  Warnings: unknown technique tokens.
"""
import argparse, csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("shotlog"); ap.add_argument("--shots"); ap.add_argument("--runtime", type=float)
    a = ap.parse_args()
    V = json.load(open(os.path.join(_common.ASSETS, "vocab.json")))
    errs, warns = [], []
    with open(a.shotlog, newline="") as fh:
        rd = csv.DictReader(fh); hdr = rd.fieldnames; rows = list(rd)
    if hdr != V["shotlog_columns"]:
        errs.append(f"header {hdr} != {V['shotlog_columns']}")
    tech = set(V["technique"])
    for r in rows:
        for k in ("act", "category", "size", "subject", "camera", "motion"):
            v = (r.get(k) or "").strip()
            if v not in V[k]:
                errs.append(f"shot {r.get('shot')}: {k}={v!r} not in vocab")
        for t in filter(None, [x.strip() for x in (r.get("technique") or "").split(";")]):
            if t not in tech:
                warns.append(f"shot {r.get('shot')}: technique {t!r} not in vocab")
        try:
            float(r["dur_s"])
        except Exception:
            errs.append(f"shot {r.get('shot')}: dur_s={r.get('dur_s')!r} not a number")
    total = sum(float(r["dur_s"]) for r in rows if re.match(r"^-?[\d.]+$", r.get("dur_s", "")))
    if a.runtime is not None and abs(total - a.runtime) > 1.0:
        errs.append(f"durations add up to {total:.2f}s but runtime is {a.runtime:.2f}s")
    if a.shots:
        with open(a.shots) as fh:
            det = [r["shot"] for r in csv.DictReader(fh)]
        logged = {re.match(r"^(\d+)", r["shot"]).group(1) for r in rows if re.match(r"^\d+", r["shot"])}
        missing = [s for s in det if s not in logged]
        if missing:
            errs.append(f"{len(missing)} detected shots missing from the log, e.g. {missing[:8]}")
        if a.runtime is None:
            with open(a.shots) as fh:
                end = [float(r["end_s"]) for r in csv.DictReader(fh)][-1]
            if abs(total - end) > 1.0:
                errs.append(f"durations add up to {total:.2f}s but the cut list ends at {end:.2f}s")
    name = os.path.basename(a.shotlog)
    print(f"{name}: {len(rows)} rows, {total:.1f}s logged, {len(errs)} errors, {len(warns)} warnings")
    for e in errs[:40]:
        print("  ERROR", e)
    for w in warns[:20]:
        print("  warn ", w)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
