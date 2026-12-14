#!/usr/bin/env python3
"""ONLY IF THE EDITOR ASKS FOR MARKERS (v2.3.0 default: selects are cut clips, no markers; premiere-output.md).
Turn visual-selects tables into Premiere sequence markers on a stringout timeline.

    python3 -I selects_to_markers.py --timeline timeline.tsv --out DIR selects_a.csv [selects_b.csv ...]

timeline.tsv: index, name, start, end, in, out (seconds) for every clip on V1, from get_sequence_structure
(page through clip_offset; names are the Premiere item names, which may drop the file extension).
Each select (clip, t_in, t_out) maps to timeline time  start + (t_in - in), clamped to the clip's span on the timeline.
Writes DIR/markers_NN.json (<=200 markers each, the add_markers_batch limit), DIR/markers_all.tsv (one row per marker,
for review) and prints counts plus any selects whose clip is not on the timeline.

Colors follow the grade-only rule (ORG-4; vocab.json state_markers): hero picks (rating 3) are Blue (hero note), a select
flagged tech-issue is Red (problem), everything else White. Category is in the marker name, never in its colour.  Name: "★★☆ CATEGORY · short description".  Comments: id, act_fit, flags, shot info, notes, source clip+time.
"""
import argparse, csv, json, os, re, sys

# add_markers_batch color indices: 0 Green, 1 Red, 2 Purple, 3 Orange, 4 Yellow, 5 White, 6 Blue, 7 Cyan
RED, WHITE, BLUE = 1, 5, 6


def marker_color(r):
    """ORG-4 marker set: Red = problem, Blue = hero note, else White (Green is reserved for sound)."""
    if "tech-issue" in (r.get("flags") or ""):
        return RED
    return BLUE if r["rating"] == "3" else WHITE
STARS = {"3": "★★★", "2": "★★☆", "1": "★☆☆"}


def stem(n):
    return os.path.splitext(n)[0] if re.search(r"\.(mxf|mp4|mov|wav)$", n, re.I) else n


def short(notes, n=70):
    s = re.split(r"(?<=[.;])\s|\s[-–—]\s", (notes or "").strip())[0].rstrip(".;")
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("selects", nargs="+"); ap.add_argument("--timeline", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--min-rating", type=int, default=1)
    ap.add_argument("--compact", action="store_true", help="short comments (id, acts, flags, notes<=160, src) to keep MCP payloads small; full detail stays in the CSV")
    a = ap.parse_args()
    tl = {}
    with open(a.timeline, newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            tl.setdefault(stem(r["name"]), r)
    rows, missing = [], []
    for p in a.selects:
        with open(p, newline="") as fh:
            rows += list(csv.DictReader(fh))
    markers = []
    for r in rows:
        if int(r.get("rating") or 1) < a.min_rating:
            continue
        c = tl.get(stem(r["clip"]))
        if not c:
            missing.append(r["select_id"] + " " + r["clip"]); continue
        start, end, cin = float(c["start"]), float(c["end"]), float(c["in"])
        t0 = max(start, min(end, start + float(r["t_in"]) - cin))
        t1 = max(t0, min(end, start + float(r["t_out"]) - cin))
        cat = r["category"].strip().upper()
        color = marker_color(r)
        name = f'{STARS.get(r["rating"], "")} {cat}' + (f'/{r["category_2"]}' if r.get("category_2") else "") + f' · {short(r["notes"])}'
        com = " | ".join(x for x in [
            r["select_id"],
            "acts: " + r["act_fit"] if r.get("act_fit") else "",
            "flags: " + r["flags"] if r.get("flags") else "",
            " ".join(v for v in [r.get("size"), r.get("subject"), r.get("camera_move"), r.get("motion")] if v),
            "tech: " + r["technique"] if r.get("technique") else "",
            r.get("orientation", ""),
            r.get("notes", ""),
            f'src {r["clip"]} {float(r["t_in"]):.1f}-{float(r["t_out"]):.1f}s' + (f' TC {r["src_tc_in"]}' if r.get("src_tc_in") else ""),
        ] if x)
        if a.compact:
            note = (r.get("notes") or "").strip()
            note = note if len(note) <= 160 else note[:159].rstrip() + "…"
            com = " | ".join(x for x in [r["select_id"], r.get("act_fit", ""), r.get("flags", ""), note,
                                         f'{stem(r["clip"])} @{float(r["t_in"]):.1f}s'] if x)
            name = name if len(name) <= 90 else name[:89].rstrip() + "…"
        markers.append({"time_seconds": round(t0, 4), "duration_seconds": round(t1 - t0, 4), "color": color,
                        "name": name[:255], "comments": com[:2000], "_id": r["select_id"]})
    markers.sort(key=lambda m: m["time_seconds"])
    os.makedirs(a.out, exist_ok=True)
    for f in os.listdir(a.out):
        if re.match(r"markers_\d+\.json$", f):
            os.remove(os.path.join(a.out, f))
    for i in range(0, len(markers), 200):
        with open(os.path.join(a.out, f"markers_{i // 200 + 1:02d}.json"), "w") as fh:
            json.dump([{k: v for k, v in m.items() if k != "_id"} for m in markers[i:i + 200]], fh, ensure_ascii=False)
    with open(os.path.join(a.out, "markers_all.tsv"), "w") as fh:
        fh.write("select_id\ttime_s\tdur_s\tcolor\tname\n")
        for m in markers:
            fh.write(f'{m["_id"]}\t{m["time_seconds"]}\t{m["duration_seconds"]}\t{m["color"]}\t{m["name"]}\n')
    from collections import Counter
    print(f"{len(markers)} markers in {(len(markers) + 199) // 200} batch file(s) -> {a.out}")
    print("by color:", dict(Counter(m["color"] for m in markers)))
    if missing:
        print(f"{len(missing)} selects not on the timeline:", *missing[:20], sep="\n  ")


if __name__ == "__main__":
    main()
