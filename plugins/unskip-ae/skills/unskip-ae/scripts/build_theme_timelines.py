#!/usr/bin/env python3
"""Build every theme timeline across ALL days in one command (selection.md §8; premiere-output.md).

    python3 -I build_theme_timelines.py --themes themes.json --out DIR \
        --day D1_EXPORT.xml D1_SELECTS.csv --day D2_EXPORT.xml D2_SELECTS.csv ... [--min-rating 1] [--prefix TH_] [--suffix ""]
        [--gap 0] [--clip-gap 0] [--only THEME ...] [--allow-repeats] [--skip-nonfilling] [--speed-col COL] [--markers]
    python3 -I build_theme_timelines.py --all-as BEST_OF --out DIR --day ... --day ...      # one cross-day reel
    python3 -I build_theme_timelines.py --themes themes.json --vertical VERTICAL_9x16 [--frame 2160x3840] --inventory INV.csv \
        --out DIR --day ...                                                                # the vertical-only timeline

--day       one per shooting day, in shooting order: that day's stringout export (export_as_fcp_xml, every clip whole on V1,
            linked audio below) and that day's selects table. Day order = the order given.
--themes    {"approved": true, "themes": ["TEAM_AT_WORK", "BUILD_SITE", ...]}. Refuses to build until "approved" is true:
            learn the categories from the project's own timelines, propose the list, wait for the editor's OK (selection.md §8.1).
--prefix/--suffix  name pattern: TH_<THEME> by default; follow the editor's pattern once they have one
            (PROJECT-E: --prefix PROJECT-D_ --suffix _2026 -> PROJECT-D_TEAM_AT_WORK_2026).
Theme of a select: its `themes` column, or `themes=A;B` inside `notes`, best fit FIRST.

House rules built in (editor, 2026-12-11; selection.md §8.3, premiere-output.md):
- ONE HOME PER SELECT: a select goes only into its first (best-fit) theme. BEST_OF (--all-as) is the one reel that repeats.
  --allow-repeats copies a select into every theme it lists (only when the editor asks, e.g. a person reel "even if
  clips are duplicated").
- BACK TO BACK: no black between clips or grade sections (--gap / --clip-gap default 0).
- CUT CLIPS, NO MARKERS: clip label = grade (Green/Yellow/Rose), clip name carries id, stars, category and source.
- VERTICAL ONLY IN THE VERTICAL TIMELINE: rows with orientation vertical-* (or shot_vertical=yes) are left out of every 16:9
  timeline and BEST_OF. --vertical NAME builds them into one vertical-frame sequence, grouped by theme (theme order),
  hero -> strong -> backup in each group, and writes DIR/<NAME>.motion.tsv (seq, V1 index, clip, rotation, scale) for
  assets/extendscript/set_motion.jsx: rotation from the row's `rotation` column (judged per clip from the picture; 0 for
  clips Premiere already shows upright by their rotation flag, e.g. Sony FX3), scale = fill the vertical frame (R1 4K 100,
  R1 2K 200, C80 UHD 100, FX3 100). --inventory supplies each clip's rotation flag (inventory.py `rotation`).
- Clips that don't fill a 16:9 frame at 100 % (2K in 4K, UHD in DCI) are listed; --skip-nonfilling leaves them out.
Each timeline -> DIR/<name>.xml wrapped in bin _UNSKIP AE/02_SELECTS (BEST_OF: _UNSKIP AE/04_BEST_OF), plus DIR/renames.json
(select names to apply after import: assets/extendscript/apply_renames.jsx) and DIR/routing.csv. Order: hero -> strong ->
backup, each in shooting order. Every output is re-parsed and checked (file refs defined, cut counts = table, repeated
copies identical). Exit 2 if a check fails. Read-only on media.
"""
import argparse, csv, json, os, re, sys
import xml.etree.ElementTree as ET
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_selects_reel import load_export, fill, write, write_renames_tsv, stem, is_vertical, fills_frame, file_size

GRADE = {"3": "HERO", "2": "STRONG", "1": "BACKUP"}


def themes_of(r):
    t = r.get("themes") or (re.search(r"themes=([\w;,\- ]+)", r.get("notes") or "") or [None, ""])[1]
    return [x.strip().upper() for x in re.split(r"[;,]", t) if x.strip()]


def load_day(k, export):
    """Load one day's export and prefix its file / master-clip ids with d<k>- so several days can share one sequence."""
    ex = load_export(export)
    for ci in ex["seq"].iter("clipitem"):
        f = ci.find("file")
        if f is not None:
            f.set("id", f"d{k}-{f.get('id')}")
        m = ci.find("masterclipid")
        if m is not None and m.text:
            m.text = f"d{k}-{m.text}"
    ex["files"] = {f"d{k}-{fid}": f for fid, f in ex["files"].items()}
    for f in ex["files"].values():
        f.set("id", f"d{k}-{f.get('id')}")
    return ex


def ensure_tracks(ex, rows):
    """The template sequence needs as many video/audio tracks as any day's clips use."""
    for kind, key, path in (("video", "vtracks", "media/video"), ("audio", "atracks", "media/audio")):
        need = max([ti for r in rows for k, ti, _ in r["_members"] if k == kind] + [-1]) + 1
        parent = ex["seq"].find(path)
        while len(ex[key]) < need:
            t = ET.fromstring(ET.tostring(ex[key][-1]))
            for e in list(t):
                if e.tag in ("clipitem", "transitionitem", "generatoritem"):
                    t.remove(e)
            parent.insert(list(parent).index(ex[key][-1]) + 1, t); ex[key].append(t)


def verify(path, expected):
    """Re-parse an output file: every <file id> referenced is defined; cut count and order match the table."""
    seq = ET.parse(path).getroot().find(".//sequence"); errs = []
    defined = {f.get("id") for f in seq.iter("file") if len(f)}
    refs = {f.get("id") for f in seq.iter("file")}
    errs += [f"file ref {x} never defined" for x in sorted(refs - defined)]
    if seq.findall(".//marker"):
        errs.append("markers written")
    v1 = seq.findall("media/video/track")[0].findall("clipitem")
    got = [(c, int(c.findtext("in")), int(c.findtext("out"))) for c in v1]
    if len(got) != len(expected):
        errs.append(f"cuts {len(got)} != table {len(expected)}")
    return errs, {e[0]: (g[1], g[2]) for e, g in zip(expected, got)}


def motion_for(r, ex, frame, flag_rot):
    """(rotation, scale %) that fills a vertical frame for this row's clip."""
    f = next((m[2].find("file") for m in r["_members"] if m[0] == "video"), None)
    wh = file_size(ex["files"].get(f.get("id"))) if f is not None and ex["files"].get(f.get("id")) is not None else None
    if not wh:
        return None
    w, h = wh
    if abs(int(flag_rot.get(r["clip"], 0) or 0)) % 180 == 90:
        w, h = h, w  # Premiere shows a flagged clip (FX3) upright already
    m = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)?\s*", str(r.get("rotation") or ""))
    if not m:  # e.g. "split at 12 s: -90 before, 0 after": the clip turns mid-shot, decide per piece by hand
        print(f"  {r['select_id']}: rotation {r.get('rotation')!r} is not one number: set its Motion by hand, per piece")
        return None
    rot = int(float(m.group(1) or 0))
    if abs(rot) % 180 == 90:
        w, h = h, w
    return rot, round(max(frame[0] / w, frame[1] / h) * 100, 6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--day", nargs=2, action="append", required=True, metavar=("EXPORT", "SELECTS"))
    ap.add_argument("--themes"); ap.add_argument("--out", required=True)
    ap.add_argument("--all-as", help="put every row in ONE sequence of this exact name (no theme list, no prefix), e.g. BEST_OF")
    ap.add_argument("--vertical", metavar="NAME", help="build the vertical-only timeline of this name instead of the 16:9 themes")
    ap.add_argument("--frame", default="2160x3840", help="vertical frame WxH (with --vertical)")
    ap.add_argument("--inventory", help="inventory.csv, for each clip's rotation flag (with --vertical)")
    ap.add_argument("--min-rating", type=int, default=1); ap.add_argument("--prefix", default="TH_"); ap.add_argument("--suffix", default="")
    ap.add_argument("--gap", type=float, default=0.0, help="black between grade sections (house default 0)")
    ap.add_argument("--clip-gap", type=float, default=0.0, help="black between clips (house default 0)")
    ap.add_argument("--only", nargs="*", help="build only these themes")
    ap.add_argument("--allow-repeats", action="store_true", help="copy a select into every theme it lists (only on request)")
    ap.add_argument("--skip-nonfilling", action="store_true"); ap.add_argument("--speed-col"); ap.add_argument("--markers", action="store_true")
    ap.add_argument("--bin", help="bin path for the import (default _UNSKIP AE/02_SELECTS, BEST_OF: _UNSKIP AE/04_BEST_OF)")
    a = ap.parse_args()

    if a.all_as:
        th = {"approved": True, "themes": [a.all_as]}; a.prefix = a.suffix = ""
    elif not a.themes:
        sys.exit("give --themes themes.json (approved list) or --all-as NAME")
    else:
        th = json.load(open(a.themes))
    if not th.get("approved"):
        sys.exit("themes.json is not approved: propose the list to the editor, wait for their OK, then set \"approved\": true")
    themes = [t.upper() for t in th["themes"]]
    binp = a.bin or ("_UNSKIP AE/04_BEST_OF" if a.all_as else "_UNSKIP AE/02_SELECTS")
    os.makedirs(a.out, exist_ok=True)
    flag_rot = {}
    if a.inventory:
        flag_rot = {r["clip"]: r.get("rotation") or 0 for r in csv.DictReader(open(a.inventory, newline=""))}

    rows, missing, unknown, dropped, all_files, verts = [], [], defaultdict(int), 0, {}, []
    for k, (export, selects) in enumerate(a.day, 1):
        ex = load_day(k, export); all_files.update(ex["files"])
        fr = lambda s, f=ex["fps"]: int(round(s * f))
        for r in csv.DictReader(open(selects, newline="")):
            if int(r.get("rating") or 1) < a.min_rating:
                continue
            if stem(r["clip"]) not in ex["groups"]:
                missing.append(r["select_id"]); continue
            if is_vertical(r) != bool(a.vertical):
                if is_vertical(r):
                    verts.append(r["select_id"])
                continue
            r["_members"] = ex["groups"][stem(r["clip"])]
            r["_key"] = (k, ex["order_start"][stem(r["clip"])] + fr(float(r["t_in"])))
            ts = [a.all_as.upper()] if a.all_as else themes_of(r)
            if a.vertical:
                ts = [t for t in ts if t in themes] or ts  # group under its first approved theme
            if not a.allow_repeats and not a.vertical and len(ts) > 1:
                dropped += 1; ts = ([t for t in ts if t in themes] or ts)[:1]  # one home: the first approved theme = best fit
            r["_themes"] = ts
            for t in ts:
                if t not in themes:
                    unknown[t] += 1
            rows.append(r)

    tmpl = load_day(1, a.day[0][0]); seq_wh = tmpl["size"]
    routing = open(os.path.join(a.out, "routing.csv"), "w", newline="")
    rw = csv.writer(routing); rw.writerow(["timeline", "theme", "select_id", "day", "camera", "card", "clip", "t_in", "t_out", "rating"])
    failed, inout, renames, motions, small = False, defaultdict(dict), [], [], set()
    if a.vertical:  # one sequence: groups in theme order, hero -> strong -> backup inside each
        groups = [(t, sorted((r for r in rows if r["_themes"][:1] == [t]), key=lambda r: (-int(r["rating"]), r["_key"]))) for t in themes]
        orphans = [r["select_id"] for r in rows if not r["_themes"] or r["_themes"][0] not in themes]
        plan = [(a.vertical, None, [r for _, g in groups for r in g])]
        if orphans:
            print(f"{len(orphans)} vertical selects without an approved theme (not placed):", ", ".join(orphans[:20]))
    else:
        plan = []
        for t in themes:
            if a.only and t not in [x.upper() for x in a.only]:
                continue
            plan.append((f"{a.prefix}{t}{a.suffix}", t, sorted((r for r in rows if t in r["_themes"]), key=lambda r: (-int(r["rating"]), r["_key"]))))
    for name, t, sel in plan:
        if not a.vertical:
            sm = [r for r in sel if not fills_frame(dict(size=seq_wh, files=all_files), r)]
            small |= {r["select_id"] for r in sm}
            if a.skip_nonfilling:
                sel = [r for r in sel if r not in sm]
        if not sel:
            print(f"{name}: no selects routed (a thin theme is reported, not padded)"); continue
        ex = load_day(1, a.day[0][0]); ex["files"] = all_files
        if a.vertical:
            fw, fh = (int(x) for x in a.frame.lower().split("x"))
            sc = ex["seq"].find("media/video/format/samplecharacteristics")
            sc.find("width").text, sc.find("height").text = str(fw), str(fh)
        ensure_tracks(ex, sel)
        pos, nsec, rn = fill(ex, sel, name, a.gap, a.clip_gap, section=(lambda r: r["_themes"][0]) if a.vertical else (lambda r: r["rating"]),
                             heading=(str if a.vertical else (lambda g: GRADE.get(g, g))), markers=a.markers, speed_col=a.speed_col,
                             section_note=f"{name}: hero -> strong -> backup, each in shooting order (day, then source position)")
        renames += rn
        path = os.path.join(a.out, f"{name}.xml"); write(ex["seq"], path, binp)
        errs, got = verify(path, [(r["select_id"],) for r in sel])
        for i, r in enumerate(sel):
            rw.writerow([name, t or r["_themes"][0], r["select_id"], r.get("day", ""), r.get("camera", ""), r.get("card", ""), r["clip"], r["t_in"], r["t_out"], r["rating"]])
            inout[r["select_id"]][name] = got.get(r["select_id"])
            if a.vertical:
                mo = motion_for(r, ex, (fw, fh), flag_rot)
                if mo:
                    motions.append((name, i, stem(r["clip"])) + mo)
        days = sorted({r["_key"][0] for r in sel})
        print(f"{name}: {len(sel)} cuts from days {days}, {nsec} sections, {pos / ex['fps'] / 60:.1f} min"
              + (f"  ERRORS: {errs}" if errs else ""))
        failed |= bool(errs)
    routing.close()
    json.dump(renames, open(os.path.join(a.out, "renames.json"), "w"), ensure_ascii=False, indent=0)
    write_renames_tsv(renames, os.path.join(a.out, "renames.tsv"))
    if a.vertical:
        mp = os.path.join(a.out, f"{a.vertical}.motion.tsv")
        with open(mp, "w") as fh_:
            for m in motions:
                fh_.write("\t".join(str(x) for x in m) + "\n")
        print(f"motion rows: {len(motions)} -> {mp} (apply with set_motion.jsx, then check each rotated clip with an exported frame)")
    multi = {s: d for s, d in inout.items() if len(d) > 1}
    bad = {s: d for s, d in multi.items() if len(set(d.values())) > 1}
    print(f"{len(multi)} selects in more than one timeline" + (f"; in/out identical in every copy: {'yes' if not bad else 'NO ' + str(bad)}" if multi else ""))
    if dropped:
        print(f"{dropped} selects listed several themes: placed in the first (best fit) only; --allow-repeats copies them")
    unrouted = [r["select_id"] for r in rows if not r["_themes"]]
    print(f"{len(rows)} selects read from {len(a.day)} days; {len(unrouted)} with no theme"
          + (" (each needs a logged reason, SEL-1/SEL-40)" if unrouted else ""))
    if verts and not a.vertical:
        print(f"{len(verts)} vertical selects left out of the 16:9 timelines (build them with --vertical)")
    if small:
        print(f"{len(small)} selects don't fill the 16:9 frame at 100 % {'(left out)' if a.skip_nonfilling else '(kept: ask the editor)'}:",
              ", ".join(sorted(small)[:20]))
    if unknown:
        print("themes in the table but not in the approved list (not built):", dict(unknown))
    if missing:
        print(f"{len(missing)} selects skipped (clip not in that day's export):", ", ".join(missing[:20]))
    print(f"renames after import: {len(renames)} -> {os.path.join(a.out, 'renames.tsv')} (apply_renames.jsx)")
    sys.exit(2 if failed or bad else 0)


if __name__ == "__main__":
    main()
