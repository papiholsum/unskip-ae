"""Check AE tables against assets/vocab.json before they reach the editor (or Premiere).

    python3 validate_ae.py soundbites soundbites.csv [--inventory inventory.csv]
    python3 validate_ae.py selects    selects.csv    [--inventory inventory.csv]

Errors (exit 1): wrong header; values outside the vocab; a soundbite type that doesn't belong to its act; t_in >= t_out;
duplicate ids; with --inventory: unknown clips and times past the clip's end.  Warnings: anchors without a three_q
reason, A-strength bites with poor audio, selects longer than 60 s, empty notes on 3-star selects.
Semicolon lists are allowed in: three_q (soundbites); technique, act_fit, flags (selects).
"""
import argparse, csv, collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common

YN = {"yes", "no", ""}


def split(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["soundbites", "selects"]); ap.add_argument("table"); ap.add_argument("--inventory")
    a = ap.parse_args()
    V = json.load(open(os.path.join(_common.ASSETS, "vocab.json")))
    with open(a.table, newline="") as fh:
        rd = csv.DictReader(fh); hdr = rd.fieldnames; rows = list(rd)
    errs, warns = [], []
    want = V["soundbite_columns"] if a.kind == "soundbites" else V["selects_columns"]
    extra = hdr[len(want):] if hdr[:len(want)] == want else None
    if extra is None or (a.kind != "soundbites" and set(extra) - set(V.get("selects_optional_columns", []))):
        errs.append(f"header {hdr} != {want} (+ optional {V.get('selects_optional_columns', [])})")
    inv = {}
    if a.inventory:
        with open(a.inventory, newline="") as fh:
            inv = {r["clip"]: r for r in csv.DictReader(fh)}
    idk = "bite_id" if a.kind == "soundbites" else "select_id"
    for k, n in collections.Counter(r.get(idk, "") for r in rows).items():
        if n > 1 or not k:
            errs.append(f"{idk} {k!r} used {n} times" if k else f"{n} rows without {idk}")

    def chk(r, col, allowed, multi=False, optional=False):
        vals = split(r.get(col)) if multi else [(r.get(col) or "").strip()]
        if optional and vals in ([], [""]):
            return
        for v in vals:
            if v not in allowed:
                errs.append(f"{r.get(idk)}: {col}={v!r} not in vocab")

    for r in rows:
        rid = r.get(idk)
        try:
            ti, to = float(r["t_in"]), float(r["t_out"])
            if ti < 0 or to <= ti:
                errs.append(f"{rid}: t_in {ti} / t_out {to} out of order")
        except (ValueError, KeyError, TypeError):
            errs.append(f"{rid}: t_in/t_out not numbers"); ti = to = None
        if inv:
            c = inv.get(r.get("clip", ""))
            if c is None:
                errs.append(f"{rid}: clip {r.get('clip')!r} not in inventory")
            elif to is not None and c.get("duration_s") and to > float(c["duration_s"]) + 0.05:
                errs.append(f"{rid}: t_out {to} past clip end {c['duration_s']}")
        if a.kind == "soundbites":
            chk(r, "speaker_role", V["speaker_role"]); chk(r, "act", V["soundbite_act"]); chk(r, "strength", V["strength"])
            chk(r, "audio", V["audio"]); chk(r, "three_q", V["three_q"], multi=True, optional=True)
            for col in ("on_camera", "anchor", "standalone"):
                if (r.get(col) or "").strip().lower() not in YN:
                    errs.append(f"{rid}: {col} must be yes/no")
            act = (r.get("act") or "").strip()
            if act in V["soundbite_type"] and (r.get("type") or "").strip() not in V["soundbite_type"][act]:
                errs.append(f"{rid}: type {r.get('type')!r} is not a {act} type {V['soundbite_type'][act]}")
            if not (r.get("text") or "").strip():
                errs.append(f"{rid}: empty text")
            if (r.get("anchor") or "").lower() == "yes" and not split(r.get("three_q")):
                warns.append(f"{rid}: anchor without a three_q reason")
            if r.get("strength") == "A" and r.get("audio") == "poor":
                warns.append(f"{rid}: A-strength bite with poor audio (needs cleanup or a better source)")
        else:
            cats = [c for c in V["category"] if c not in ("GRAPHIC", "BLACK")]
            chk(r, "category", cats); chk(r, "category_2", cats, optional=True); chk(r, "size", V["size"])
            chk(r, "subject", V["subject"]); chk(r, "camera_move", V["camera"]); chk(r, "motion", V["motion"])
            chk(r, "technique", V["technique"], multi=True, optional=True); chk(r, "rating", V["selects_rating"])
            chk(r, "act_fit", V["act"], multi=True, optional=True)  # B-roll often has no act: OTHER or empty is fine
            chk(r, "flags", V["selects_flags"], multi=True, optional=True); chk(r, "orientation", V["orientation"])
            if ti is not None and to is not None and to - ti > 60:
                warns.append(f"{rid}: select is {to - ti:.0f} s long (split it?)")
            if r.get("rating") == "3" and not (r.get("notes") or "").strip():
                warns.append(f"{rid}: 3-star select without a note on why")
    for e in errs[:60]:
        print("ERROR", e)
    for w in warns[:30]:
        print("warn ", w)
    print(f"{os.path.basename(a.table)}: {len(rows)} rows, {len(errs)} errors, {len(warns)} warnings")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
